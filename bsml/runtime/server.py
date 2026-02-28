"""Flask-based server for serving transpiled BSML pages.

Scans the output directory for transpiled Python modules and registers
Flask routes mirroring the original .cfm path structure.
"""

from __future__ import annotations

import importlib.util
import logging
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

from flask import Flask, Response, make_response, redirect, request

from bsml.config import load_config
from bsml.runtime.cf_struct import CFStruct
from bsml.runtime.exceptions import CFAbort, CFLocation
from bsml.runtime.output_buffer import OutputBuffer
from bsml.runtime.scope_manager import ScopeManager
from bsml.runtime.session_store import MemorySessionStore, SessionStore
from bsml.services.database import DatabaseService


logger: logging.Logger = logging.getLogger("bsml.server")


class BSMLServer:
    """Serves transpiled BSML pages via Flask."""

    def __init__(self, output_dir: str, config: dict[str, Any] | None = None):
        self.output_dir: Path = Path(output_dir)
        self.config: dict[str, Any] = config or {}
        self.app: Flask = Flask(__name__)
        self._modules: dict[str, ModuleType] = {}
        self._database_service: DatabaseService = DatabaseService()
        self._session_store: SessionStore = self._create_session_store()
        self._email_service: Any = self._create_email_service()
        self._file_service: Any = self._create_file_service()
        self._http_service: Any = self._create_http_service()
        self._application_scope: CFStruct = CFStruct()
        self._server_scope: CFStruct = CFStruct()
        self._server_scope["COLDFUSION"] = CFStruct({"PRODUCTNAME": "BSML", "PRODUCTVERSION": "0.1.0"})
        self._application_module: ModuleType | None = None
        self._request_end_module: ModuleType | None = None
        self._configure_datasources()
        self._load_lifecycle_modules()
        self._setup_routes()

    def _create_session_store(self) -> SessionStore:
        """Create a session store from config."""
        session_config: dict[str, Any] = self.config.get("session", {})
        timeout: int = session_config.get("timeout", 1800)
        return MemorySessionStore(timeout_seconds=timeout)

    def _create_email_service(self) -> Any:
        """Create an email service from config, if configured."""
        email_config: dict[str, Any] = self.config.get("email", {})
        if not email_config:
            return None
        try:
            from bsml.services.email_service import EmailService
            return EmailService(email_config)
        except Exception as e:
            logger.warning(f"Email service not available: {type(e).__name__}: {str(e)}")
            return None

    def _create_file_service(self) -> Any:
        """Create a file service from config."""
        file_config: dict[str, Any] = self.config.get("files", {})
        sandbox_root: str = file_config.get("sandbox_root", ".")
        try:
            from bsml.services.file_service import FileService
            return FileService(sandbox_root=sandbox_root)
        except Exception as e:
            logger.warning(f"File service not available: {type(e).__name__}: {str(e)}")
            return None

    def _create_http_service(self) -> Any:
        """Create an HTTP service."""
        try:
            from bsml.services.http_service import HttpService
            return HttpService()
        except Exception as e:
            logger.warning(f"HTTP service not available: {type(e).__name__}: {str(e)}")
            return None

    def _configure_datasources(self) -> None:
        """Configure database datasources from the [datasources] config section."""
        datasources: dict[str, Any] = self.config.get("datasources", {})
        for name, ds_config in datasources.items():
            if isinstance(ds_config, dict):
                connection_string: str = ds_config.get("connection_string", "")
                if connection_string:
                    self._database_service.configure_datasource(name, connection_string)

    def _load_lifecycle_modules(self) -> None:
        """Load Application.cfm and OnRequestEnd.cfm if present."""
        app_file: Path = self.output_dir / "Application.py"
        if app_file.exists():
            self._application_module = self._load_module(app_file, "bsml_output._Application")
        req_end_file: Path = self.output_dir / "OnRequestEnd.py"
        if req_end_file.exists():
            self._request_end_module = self._load_module(req_end_file, "bsml_output._OnRequestEnd")

    def _setup_routes(self) -> None:
        """Scan output dir and register routes for each transpiled module."""
        if not self.output_dir.exists():
            return

        for py_file in sorted(self.output_dir.rglob("*.py")):
            if py_file.name.startswith("_"):
                continue
            # Skip lifecycle files (Application.py, OnRequestEnd.py)
            if py_file.name in ("Application.py", "OnRequestEnd.py"):
                continue
            rel_path: Path = py_file.relative_to(self.output_dir)
            # Convert path to URL route: pages/foo.py -> /pages/foo.cfm
            route_path: str = "/" + str(rel_path.with_suffix(".cfm"))
            # Also register without .cfm for convenience
            module_name: str = f"bsml_output.{rel_path.stem}"

            self._register_route(route_path, py_file, module_name)
            # Register index.cfm as /
            if rel_path.name == "index.py":
                parent_route: str = "/" + str(rel_path.parent)
                if parent_route == "/.":
                    parent_route = "/"
                self._register_route(parent_route, py_file, module_name + "_index")

    def _register_route(self, route: str, py_file: Path, module_name: str) -> None:
        """Register a single Flask route for a transpiled module."""
        def make_handler(path: Path, mod_name: str):
            def handler(**kwargs: Any) -> Response | str:
                return self._render_page(path, mod_name)
            handler.__name__ = f"handler_{mod_name.replace('.', '_')}"
            return handler

        self.app.add_url_rule(
            route,
            endpoint=module_name,
            view_func=make_handler(py_file, module_name),
            methods=["GET", "POST"],
        )

    def _load_module(self, py_file: Path, module_name: str) -> ModuleType:
        """Load (or reload) a transpiled Python module."""
        spec = importlib.util.spec_from_file_location(module_name, py_file)
        if spec is None or spec.loader is None:
            raise ImportError(f"Cannot load module from {py_file}")
        module: ModuleType = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        self._modules[module_name] = module
        return module

    def _render_page(self, py_file: Path, module_name: str) -> Response | str:
        """Execute a transpiled module's render() function."""
        module: ModuleType = self._load_module(py_file, module_name)

        scope_manager: ScopeManager = ScopeManager()
        output: OutputBuffer = OutputBuffer()

        # Make services available to generated code
        scope_manager._database_service = self._database_service
        scope_manager._session_store = self._session_store
        scope_manager._email_service = self._email_service
        scope_manager._file_service = self._file_service
        scope_manager._http_service = self._http_service

        # Populate shared scopes
        application_scope: CFStruct = scope_manager.get_scope("application")
        for key, value in self._application_scope.items():
            application_scope[key] = value
        server_scope: CFStruct = scope_manager.get_scope("server")
        for key, value in self._server_scope.items():
            server_scope[key] = value

        # Populate URL scope from query parameters
        for key, value in request.args.items():
            scope_manager.set("url", key, value)

        # Populate FORM scope from form data
        for key, value in request.form.items():
            scope_manager.set("form", key, value)

        # Populate CGI scope with basic request info
        cgi_scope: CFStruct = scope_manager.get_scope("cgi")
        cgi_scope["SERVER_NAME"] = request.host.split(":")[0]
        cgi_scope["SERVER_PORT"] = str(request.host.split(":")[-1]) if ":" in request.host else "80"
        cgi_scope["SCRIPT_NAME"] = request.path
        cgi_scope["PATH_INFO"] = request.path
        cgi_scope["QUERY_STRING"] = request.query_string.decode("utf-8")
        cgi_scope["REQUEST_METHOD"] = request.method
        cgi_scope["HTTP_HOST"] = request.host
        cgi_scope["HTTP_USER_AGENT"] = request.headers.get("User-Agent", "")
        cgi_scope["REMOTE_ADDR"] = request.remote_addr or "127.0.0.1"
        cgi_scope["CONTENT_TYPE"] = request.content_type or ""
        cgi_scope["HTTP_REFERER"] = request.headers.get("Referer", "")
        cgi_scope["HTTP_ACCEPT"] = request.headers.get("Accept", "")

        # Populate COOKIE scope from request cookies
        for key, value in request.cookies.items():
            scope_manager.set("cookie", key, value)

        # Session management
        session_id: str | None = request.cookies.get("CFID")
        if session_id:
            session_data: CFStruct | None = self._session_store.get(session_id)
            if session_data is not None:
                session_scope: CFStruct = scope_manager.get_scope("session")
                for key, value in session_data.items():
                    session_scope[key] = value
            else:
                session_id = self._session_store.create()
        else:
            session_id = self._session_store.create()

        scope_manager.set("session", "SESSIONID", session_id)
        scope_manager.set("session", "CFID", session_id)

        try:
            # Run Application.cfm before the page
            if self._application_module and hasattr(self._application_module, "render"):
                self._application_module.render(scope_manager, output)

            # Run the actual page
            if hasattr(module, "render"):
                module.render(scope_manager, output)
            else:
                return f"Module {module_name} has no render() function", 500

            # Run OnRequestEnd.cfm after the page
            if self._request_end_module and hasattr(self._request_end_module, "render"):
                self._request_end_module.render(scope_manager, output)

        except CFAbort as e:
            if e.show_error:
                output.write_raw(e.show_error)
        except CFLocation as e:
            resp: Response = redirect(e.url, code=e.status_code)
            self._apply_cookies(resp, scope_manager, session_id)
            return resp

        # Build response
        resp = make_response(output.get_output())
        resp.content_type = "text/html; charset=utf-8"

        # Save session data back
        session_scope = scope_manager.get_scope("session")
        self._session_store.set(session_id, session_scope)

        # Apply cookies (session + cfcookie)
        self._apply_cookies(resp, scope_manager, session_id)

        # Sync application scope back
        app_scope: CFStruct = scope_manager.get_scope("application")
        for key, value in app_scope.items():
            self._application_scope[key] = value

        return resp

    def _apply_cookies(self, resp: Response, scope_manager: ScopeManager, session_id: str) -> None:
        """Apply session cookie and any pending cfcookie values to the response."""
        resp.set_cookie("CFID", session_id, httponly=True, samesite="Lax")

        # Apply pending cfcookie values
        if hasattr(scope_manager, "_pending_cookies"):
            for cookie_info in scope_manager._pending_cookies:
                name: str = cookie_info.get("name", "")
                value: str = cookie_info.get("value", "")
                expires: str | None = cookie_info.get("expires")
                if expires and expires.lower() == "now":
                    resp.set_cookie(name, "", expires=0)
                elif expires and expires.lower() == "never":
                    resp.set_cookie(name, value, max_age=365 * 24 * 60 * 60)
                else:
                    resp.set_cookie(name, value)

    def run(self) -> None:
        """Start the Flask development server."""
        host: str = self.config.get("server", {}).get("host", "127.0.0.1")
        port: int = self.config.get("server", {}).get("port", 5000)
        debug: bool = self.config.get("server", {}).get("debug", False)
        self.app.run(host=host, port=port, debug=debug)
