# BSML

The name's not what you think… it's **Ben S's Markup Language**. Ben loves ColdFusion.

This is a (mostly)-just-for-fun transpiler from CFML 5 to Flask. Write CFML, get… something reasonably modern.

## Requirements

- Python 3.11+
- macOS / Linux

## Installation

**Don't forget to enter the key you wrote on the Macromedia CD you copied from a friend!**

(That was a joke.)

```bash
python3 -m venv venv
source venv/bin/activate
pip install -e ".[dev]"
```

The `[dev]` extra pulls in `requests` (for `<cfhttp>`) and `pytest`.

## Try the Demo Site

```bash
bsml transpile demo_site/ /tmp/demo_output/ --config demo_site/retro_fusion.toml
bsml serve /tmp/demo_output/ --config demo_site/retro_fusion.toml
```

Open http://localhost:5000/setup.cfm to create and seed the SQLite database, then navigate from the home page.

## Transpiling Your Own Project

### 1. Create a config file

Create `retro_fusion.toml` in your project root:

```toml
[app]
name = "My App"

[server]
host = "127.0.0.1"
port = 5000
debug = true

[datasources.myDSN]
connection_string = "sqlite:///path/to/app.db"

# Optional
[session]
timeout = 1800

[files]
sandbox_root = "path/to/allowed/directory"
```

The `connection_string` value is any valid [SQLAlchemy URL](https://docs.sqlalchemy.org/en/20/core/engines.html#database-urls) -- SQLite, PostgreSQL, MySQL, etc.

### 2. Transpile

```bash
bsml transpile <source_dir> <output_dir> --config retro_fusion.toml
```

This walks `<source_dir>` recursively, converts every `.cfm` file to a Python module under `<output_dir>`, and mirrors the directory structure.

### 3. Serve

```bash
bsml serve <output_dir> --config retro_fusion.toml
```

Routes are derived from the file paths: `pages/login.cfm` becomes `/pages/login.cfm`. An `index.cfm` in any directory also registers as that directory's `/` route.

### Lifecycle files

- `Application.cfm` -- runs before every request (same as CF)
- `OnRequestEnd.cfm` -- runs after every request

Place these in the root of your source directory.

### What's supported

Tags: `cfset`, `cfoutput`, `cfif`/`cfelseif`/`cfelse`, `cfswitch`/`cfcase`/`cfdefaultcase`, `cfloop` (index, list, condition, query, collection), `cfquery`/`cfqueryparam`, `cfinsert`, `cfupdate`, `cftransaction`, `cfinclude`, `cffunction`/`cfargument`/`cfreturn`, `cfinvoke`, `cfmodule`, `cfparam`, `cfsilent`, `cfsavecontent`, `cfdump`, `cftry`/`cfcatch`/`cfthrow`/`cfrethrow`, `cflocation`, `cfabort`, `cfexit`, `cfcookie`, `cfapplication`, `cflock`, `cflogin`/`cfloginuser`/`cflogout`, `cfmail`, `cffile`, `cfdirectory`, `cfhttp`/`cfhttpparam`, `cfheader`, `cfcontent`, `cflog`, `cfsetting`, `cfscript`.

`<cfscript>` supports assignments, `if`/`else if`/`else`, `for`, `while`, `do-while`, `switch`/`case`/`default`, and `WriteOutput()`.

~190 built-in functions across string, numeric, date/time, list, array, struct, query, decision, conversion, and misc categories.

Target dialect is **CF5** -- no CFCs or `<cfcomponent>`.

## Running Tests

```bash
pytest tests/ -v
```
