# BSML: the CFML-to-Python Transpiler (Technical Specification)

## Project: "BSML" — A ColdFusion Runtime Replacement

---

## 1. Overview

This document specifies the design and implementation of a transpiler that accepts ColdFusion Markup Language (CFML) as input and produces executable Python-backed web applications using Jinja2 as the templating engine. The goal is not merely to migrate a single codebase, but to create a general-purpose tool that allows authors to write new sites in CFML and have them rendered and served by a modern Python stack.

The system should support ColdFusion 5-era syntax and semantics as the primary target dialect. It will not support CF's Java integration or CFXAPI.

---

## 2. Architecture

### 2.1 High-Level Pipeline

```
CFML Source (.cfm, .cfc files)
        │
        ▼
┌─────────────────┐
│   CFML Parser   │  ← Tokenizes and builds AST from CFML tags + expressions
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Transpiler Core │  ← Converts AST to Jinja2 templates + Python function defs
└────────┬────────┘
         │
         ▼
┌───────────────────────────────────────────┐
│  Output Layer                             │
│  ├── Jinja2 Templates (.html)             │
│  ├── Python Route Handlers (Flask/FastAPI)│
│  └── Python Function Modules (.py)        │
└────────┬──────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────┐
│  Runtime Layer                           │
│  ├── Scope Manager (variables, session…) │
│  ├── Email Service Adapter               │
│  ├── Database Service Adapter            │
│  └── Sandbox / Security Layer            │
└──────────────────────────────────────────┘
```

### 2.2 Technology Stack

| Component | Technology |
|---|---|
| Templating Engine | Jinja2 |
| Web Framework | Flask (simpler) or FastAPI (async) |
| Database | SQLAlchemy (supports SQLite, PostgreSQL, MySQL) |
| Email | smtplib + pluggable backends (SendGrid, SES, Mailgun) |
| Session Storage | Server-side with cookie-based session ID (Flask-Session or equivalent, backed by filesystem, Redis, or SQLite) |
| Language | Python 3.10+ |

---

## 3. The CFML Parser

### 3.1 Responsibilities

The parser must tokenize CFML source files and produce an abstract syntax tree (AST). CFML is an XML-like tag language interspersed with expression syntax. The parser must handle:

- Standard CFML tags (see Section 5)
- Nested tags and tag bodies
- CFML expressions inside `#...#` delimiters (e.g., `#variables.name#`)
- Attribute expressions (e.g., `<cfset x = now()>`)
- Raw HTML passthrough (anything not a CF tag is emitted as-is)
- ColdFusion comments: `<!--- comment --->`

### 3.2 Recommended Approach

Use a custom recursive-descent parser or a library like `lxml` for initial tag extraction, combined with a custom expression parser for the `#...#` interpolation and attribute expressions. Python's `pyparsing` library is a strong candidate for the expression grammar.

### 3.3 Expression Language

ColdFusion's expression language supports:

- Arithmetic: `+`, `-`, `*`, `/`, `MOD`, `\` (integer division)
- Comparison: `EQ`, `NEQ`, `GT`, `GTE`, `LT`, `LTE`, `IS`, `IS NOT`, `CONTAINS`
- Logical: `AND`, `OR`, `NOT`, `XOR`, `IMP`, `EQV`
- String concatenation: `&`
- Ternary-style: not available in CF4/5 (use `IIF()` function instead)
- Function calls: `functionName(arg1, arg2)`
- Struct/array access: `myStruct.key`, `myArray[1]` (1-indexed!)

**Critical note:** ColdFusion arrays are 1-indexed. The transpiler must account for this when converting to Python's 0-indexed lists.

---

## 4. Variable Scoping

### 4.1 ColdFusion Scope Hierarchy

ColdFusion resolves unqualified variables by searching scopes in a defined order. For CF4/5, the relevant scopes are:

| Scope | Description | Python Mapping |
|---|---|---|
| `LOCAL` | Local to the current function | Python local variables |
| `ARGUMENTS` | Function arguments | Python function parameters |
| `VARIABLES` | Page-level (default scope) | `context["variables"]` dict passed to Jinja |
| `FORM` | POST data | `request.form` (Flask) |
| `URL` | GET query string parameters | `request.args` (Flask) |
| `CGI` | Server environment variables | `request.environ` mapped to CF CGI keys |
| `COOKIE` | Browser cookies | `request.cookies` |
| `SESSION` | Per-user session data (cookie-based ID) | Server-side session store keyed by cookie |
| `APPLICATION` | Shared across all users of an app | Application-wide singleton dict |
| `SERVER` | Server-wide | Global config dict |

### 4.2 Implementation Strategy

Create a `ScopeManager` class that:

1. Holds references to all scope dictionaries for the current request.
2. Implements `resolve(name)` that walks the scope chain in ColdFusion's defined order when an unqualified variable name is used.
3. Implements `set(scope, name, value)` for qualified variable assignments.
4. Is instantiated per-request and injected into the Jinja2 rendering context.

```python
class ScopeManager:
    SCOPE_ORDER = [
        "local", "arguments", "variables", "form",
        "url", "cgi", "cookie", "session",
        "application", "server"
    ]

    def resolve(self, name):
        for scope in self.SCOPE_ORDER:
            if name in self.scopes[scope]:
                return self.scopes[scope][name]
        raise UndefinedVariableError(name)
```

### 4.3 Session Scope

- Generate a unique session ID (UUID).
- Store in a cookie named `CFID` / `CFTOKEN` (matching ColdFusion convention) or a single modern session cookie.
- Server-side session store options: in-memory dict (development), SQLite table, Redis (production).
- Session timeout should be configurable (ColdFusion default was 20 minutes).

### 4.4 Application Scope

- Defined by `<cfapplication>` tag attributes (name, session management toggle, session timeout, etc.).
- Stored in a process-level singleton dict keyed by application name.

---

## 5. Complete CFML Tag Reference and Translation

This is the comprehensive list of CFML tags relevant to ColdFusion 4/5. Each entry includes the translation strategy.

### 5.1 Core Control Flow

| CFML Tag | Purpose | Translation Target |
|---|---|---|
| `<cfif>` / `<cfelseif>` / `<cfelse>` | Conditional logic | Jinja2 `{% if %}` / `{% elif %}` / `{% else %}` |
| `<cfloop>` | Looping (index, condition, query, list, collection) | Jinja2 `{% for %}` with appropriate iteration |
| `<cfbreak>` | Exit a loop | Custom Jinja extension or restructured logic |
| `<cfswitch>` / `<cfcase>` / `<cfdefaultcase>` | Switch/case | Chain of `{% if %}` / `{% elif %}` / `{% else %}` |
| `<cfabort>` | Stop page processing | Raise a custom `CFAbort` exception caught by the framework |
| `<cfexit>` | Exit a custom tag | Raise a custom `CFExit` exception |
| `<cftry>` / `<cfcatch>` / `<cfthrow>` / `<cfrethrow>` | Error handling | Python `try`/`except`/`raise` in generated code |

### 5.2 Variable Manipulation

| CFML Tag | Purpose | Translation Target |
|---|---|---|
| `<cfset>` | Assign a variable | Jinja2 `{% set %}` or Python assignment in generated code |
| `<cfparam>` | Set a default value if variable doesn't exist | `{% if x is not defined %}{% set x = default %}{% endif %}` or Python-side defaulting |
| `<cfdump>` | Debug output of a variable | Custom Jinja macro that renders an HTML debug table |
| `<cfsavecontent>` | Capture output into a variable | Jinja2 `{% set var %}...{% endset %}` (block assignment) |

### 5.3 Output

| CFML Tag | Purpose | Translation Target |
|---|---|---|
| `<cfoutput>` | Render expressions (enables `#...#` interpolation) | Jinja2 `{{ expression }}` — the transpiler converts `#expr#` to `{{ expr }}` |
| `<cfcontent>` | Set content type / serve binary | Flask `Response` with appropriate content type |
| `<cfheader>` | Set HTTP response headers | Flask `response.headers` |
| `<cfflush>` | Flush output buffer | Streaming response in Flask |
| `<cfsilent>` | Suppress output | Jinja2 — simply don't emit content in that block |

### 5.4 Includes and Modules

| CFML Tag | Purpose | Translation Target |
|---|---|---|
| `<cfinclude>` | Include another CFM file | Jinja2 `{% include "file.html" %}` with shared context |
| `<cfmodule>` | Call a custom tag | Jinja2 macro or Python function call |
| `<cfimport>` | Import a tag library | Map to a Python module import |
| Custom tags (in `/customtags/`) | Reusable tag-based components | Jinja2 macros or Python-side rendering functions |

### 5.5 Database

| CFML Tag | Purpose | Translation Target |
|---|---|---|
| `<cfquery>` | Execute SQL query | Python function using SQLAlchemy; result stored as a query object (list of dicts) |
| `<cfqueryparam>` | Parameterized query value (SQL injection prevention) | SQLAlchemy bound parameters |
| `<cfinsert>` | Shortcut for INSERT | Generated SQLAlchemy INSERT |
| `<cfupdate>` | Shortcut for UPDATE | Generated SQLAlchemy UPDATE |
| `<cfstoredproc>` / `<cfprocparam>` / `<cfprocresult>` | Call stored procedures | SQLAlchemy `connection.execute(text("CALL ..."))` |
| `<cftransaction>` | Wrap queries in a transaction | SQLAlchemy `with engine.begin()` |

**Database configuration** should be defined in the `retro_fusion.toml` as described below.

**Query result objects** must behave like ColdFusion query objects:
- `query.RecordCount` → `len(result)`
- `query.ColumnList` → comma-separated column names
- `query.columnName` in a `<cfloop query="...">` → current row's column value
- Support 1-indexed `query.columnName[rowNumber]` access

### 5.6 Email

| CFML Tag | Purpose | Translation Target |
|---|---|---|
| `<cfmail>` | Send email | Python `smtplib` or pluggable email backend |
| `<cfmailparam>` | Attach files or set headers | Attachments via `email.mime` |
| `<cfmailpart>` | Multi-part messages (HTML + plain text) | MIME multipart construction |
| `<cfpop>` | Retrieve email via POP3 | Python `poplib` |

**Email configuration:**

```python
EMAIL = {
    "backend": "smtp",  # or "sendgrid", "ses", "mailgun"
    "smtp_host": "smtp.example.com",
    "smtp_port": 587,
    "smtp_user": "",
    "smtp_password": "",
    "use_tls": True,
    # For third-party services:
    "api_key": "",
    "from_default": "noreply@candleline.org"
}
```

### 5.7 File Operations

| CFML Tag | Purpose | Translation Target |
|---|---|---|
| `<cffile>` | Read, write, upload, copy, rename, delete files | Python `open()`, `shutil`, file upload handling in Flask |
| `<cfdirectory>` | List, create, rename, delete directories | Python `os` / `pathlib` |

**Security note:** File operations must be sandboxed to a configurable root directory. No path traversal allowed.

### 5.8 HTTP and Network

| CFML Tag | Purpose | Translation Target |
|---|---|---|
| `<cfhttp>` | Make HTTP requests | Python `requests` library |
| `<cfhttpparam>` | Set HTTP request parameters | `requests` params, headers, body |
| `<cfftp>` | FTP operations | Python `ftplib` |
| `<cfldap>` | LDAP queries | Python `ldap3` (implement only if needed) |

### 5.9 Forms and Validation

| CFML Tag | Purpose | Translation Target |
|---|---|---|
| `<cfform>` | Enhanced HTML form | Generates `<form>` HTML with optional JS validation |
| `<cfinput>` | Form input with validation | Generates `<input>` with validation attributes/JS |
| `<cfselect>` | Dropdown bound to query | Jinja2 loop generating `<select>` / `<option>` |
| `<cftextarea>` | Textarea | HTML `<textarea>` |
| `<cfgrid>` / `<cfgridcolumn>` | Data grid | HTML table (or skip for simplicity) |
| `<cftree>` / `<cftreeitem>` | Tree widget | HTML nested lists (or skip) |

### 5.10 Session and Application Management

| CFML Tag | Purpose | Translation Target |
|---|---|---|
| `<cfapplication>` | Define app name, session settings | Python config; initializes `ScopeManager` for the app |
| `<cflogin>` / `<cfloginuser>` / `<cflogout>` | Authentication framework | Session-based auth in Python |
| `<cfcookie>` | Set a cookie | Flask `response.set_cookie()` |
| `<cflock>` | Thread-safe access to shared scopes | Python `threading.Lock` around scope access |

### 5.11 Utility Tags

| CFML Tag | Purpose | Translation Target |
|---|---|---|
| `<cflocation>` | HTTP redirect | Flask `redirect()` |
| `<cfschedule>` | Scheduled tasks | Python `APScheduler` or cron job |
| `<cfsetting>` | Control output settings (e.g., enable/disable output) | Transpiler-level flag |
| `<cflog>` | Write to log file | Python `logging` module |
| `<cfwddx>` | Serialize/deserialize WDDX (XML data format) | Python XML serialization (or JSON alternative) |
| `<cfregistry>` | Windows registry access | Skip (not relevant to modern deployment) |
| `<cfobject>` | Instantiate COM/CORBA/Java objects | Skip (out of scope) |
| `<cfexecute>` | Run system commands | **Block by default** — extreme security risk |
| `<cfsearch>` / `<cfindex>` / `<cfcollection>` | Verity full-text search | Optional: Whoosh or Elasticsearch integration |
| `<cfreport>` | Crystal Reports integration | Skip |
| `<cfchart>` / `<cfchartseries>` / `<cfchartdata>` | Charting | Optional: generate Chart.js or similar |

### 5.12 Component Tags (ColdFusion 5+)

| CFML Tag | Purpose | Translation Target |
|---|---|---|
| `<cfcomponent>` | Define a CFC (component/class) | Python class |
| `<cffunction>` | Define a function/method | Python function or class method |
| `<cfargument>` | Declare function parameter | Python function parameter with default |
| `<cfreturn>` | Return a value | Python `return` |
| `<cfinvoke>` / `<cfinvokeargument>` | Call a function/method | Python function call |
| `<cfproperty>` | Component property declaration | Python class attribute |

---

## 6. Built-in Functions

ColdFusion ships with hundreds of built-in functions. These must be implemented as Python functions available in the transpiled code's namespace. Below are the categories and key functions.

### 6.1 String Functions

`Len`, `Left`, `Right`, `Mid`, `Find`, `FindNoCase`, `FindOneOf`, `REFind`, `REFindNoCase`, `Replace`, `ReplaceNoCase`, `ReplaceList`, `REReplace`, `REReplaceNoCase`, `Trim`, `LTrim`, `RTrim`, `UCase`, `LCase`, `Reverse`, `RepeatString`, `SpanIncluding`, `SpanExcluding`, `Insert`, `RemoveChars`, `Asc`, `Chr`, `Val`, `Compare`, `CompareNoCase`, `Wrap`, `StripCR`, `FormatBaseN`, `InputBaseN`, `ToString`, `JSStringFormat`, `HTMLEditFormat`, `HTMLCodeFormat`, `URLEncodedFormat`, `URLDecode`, `XMLFormat`

### 6.2 Numeric / Math Functions

`Abs`, `Ceiling`, `Floor`, `Round`, `Int`, `Fix`, `Sgn`, `Max`, `Min`, `Sqr`, `Log`, `Log10`, `Exp`, `Pi`, `Sin`, `Cos`, `Tan`, `ASin`, `ACos`, `ATn`, `Rand`, `Randomize`, `RandRange`, `BitAnd`, `BitOr`, `BitXor`, `BitNot`, `BitSHLN`, `BitSHRN`, `IncrementValue`, `DecrementValue`, `NumberFormat`, `DecimalFormat`, `DollarFormat`, `IsNumeric`

### 6.3 Date/Time Functions

`Now`, `CreateDate`, `CreateTime`, `CreateDateTime`, `CreateODBCDate`, `CreateODBCTime`, `CreateODBCDateTime`, `DateFormat`, `TimeFormat`, `DateAdd`, `DateDiff`, `DatePart`, `DateCompare`, `Day`, `DayOfWeek`, `DayOfWeekAsString`, `DayOfYear`, `DaysInMonth`, `DaysInYear`, `Month`, `MonthAsString`, `Quarter`, `Week`, `Year`, `Hour`, `Minute`, `Second`, `GetTickCount`, `IsDate`, `ParseDateTime`, `LSDateFormat`, `LSTimeFormat`, `LSParseDateTime`, `FirstDayOfMonth`, `GetHTTPTimeString`

### 6.4 List Functions (ColdFusion lists are delimited strings)

`ListLen`, `ListFirst`, `ListLast`, `ListRest`, `ListGetAt`, `ListSetAt`, `ListAppend`, `ListPrepend`, `ListInsertAt`, `ListDeleteAt`, `ListFind`, `ListFindNoCase`, `ListContains`, `ListContainsNoCase`, `ListChangeDelims`, `ListSort`, `ListValueCount`, `ListValueCountNoCase`, `ListQualify`, `ListToArray`, `ArrayToList`

**Important:** ColdFusion "lists" are comma-delimited (or custom-delimited) strings, not arrays. Implement a `CFList` helper class or set of functions that operate on delimited strings.

### 6.5 Array Functions

`ArrayNew`, `ArrayLen`, `ArrayAppend`, `ArrayPrepend`, `ArrayInsertAt`, `ArrayDeleteAt`, `ArraySet`, `ArraySort`, `ArrayClear`, `ArrayResize`, `ArraySwap`, `ArrayMin`, `ArrayMax`, `ArrayAvg`, `ArraySum`, `ArrayToList`, `ArrayIsEmpty`, `IsArray`

**Remember:** ColdFusion arrays are 1-indexed.

### 6.6 Structure (Struct) Functions

`StructNew`, `StructInsert`, `StructUpdate`, `StructDelete`, `StructClear`, `StructCopy`, `StructCount`, `StructFind`, `StructFindKey`, `StructFindValue`, `StructGet`, `StructKeyArray`, `StructKeyList`, `StructKeyExists`, `StructSort`, `StructAppend`, `StructIsEmpty`, `IsStruct`, `Duplicate`

### 6.7 Query Functions

`QueryNew`, `QueryAddRow`, `QueryAddColumn`, `QuerySetCell`, `QuotedValueList`, `ValueList`, `IsQuery`

### 6.8 Decision/Type-checking Functions

`IsDefined`, `IsSimpleValue`, `IsNumeric`, `IsDate`, `IsArray`, `IsStruct`, `IsQuery`, `IsBoolean`, `IsObject`, `IsBinary`, `IsCustomFunction`, `ParameterExists` (deprecated, but may appear in old code)

### 6.9 Conversion/Formatting Functions

`Val`, `Int`, `ToString`, `ToBase64`, `ToBinary`, `NumberFormat`, `DecimalFormat`, `DollarFormat`, `YesNoFormat`, `LSNumberFormat`, `LSCurrencyFormat`, `LSEuroCurrencyFormat`

### 6.10 Miscellaneous Functions

`Evaluate`, `DE` (delay evaluation), `IIF`, `SetVariable`, `GetMetaData`, `Hash`, `Encrypt`, `Decrypt`, `GenerateSecretKey`, `GetTempFile`, `GetTempDirectory`, `GetDirectoryFromPath`, `GetFileFromPath`, `ExpandPath`, `CreateUUID`, `GetLocale`, `SetLocale`, `GetTimeZoneInfo`, `WriteOutput`

### 6.11 Implementation Strategy for Functions

Create a Python module `cf_builtins.py` containing all built-in functions. Each function should:

1. Accept loosely-typed arguments (mimic ColdFusion's type coercion).
2. Use 1-indexed semantics where ColdFusion expects it (arrays, string positions from `Mid`, `Find`, etc.).
3. Be injected into the Jinja2 global namespace so they are callable from templates.

```python
# Example implementations
def cf_len(value):
    return len(str(value))

def cf_mid(string, start, count):
    # ColdFusion Mid() is 1-indexed
    s = str(string)
    return s[start - 1 : start - 1 + count]

def cf_now():
    return datetime.datetime.now()

def cf_list_len(list_str, delimiter=","):
    if not list_str:
        return 0
    return len(list_str.split(delimiter))
```

Register all functions in the Jinja2 environment:

```python
env = jinja2.Environment(loader=...)
env.globals["Len"] = cf_len
env.globals["Mid"] = cf_mid
env.globals["Now"] = cf_now
env.globals["ListLen"] = cf_list_len
# ... all other functions
```

---

## 7. Function Translation (`<cffunction>`)

### 7.1 CFML Function Syntax

```xml
<cffunction name="getVolunteerName" returntype="string" access="public">
    <cfargument name="volunteerID" type="numeric" required="yes">
    <cfargument name="format" type="string" required="no" default="full">

    <cfquery name="q" datasource="myDSN">
        SELECT firstName, lastName FROM volunteers
        WHERE id = <cfqueryparam value="#arguments.volunteerID#" cfsqltype="cf_sql_integer">
    </cfquery>

    <cfif arguments.format EQ "full">
        <cfreturn q.firstName & " " & q.lastName>
    <cfelse>
        <cfreturn q.lastName>
    </cfif>
</cffunction>
```

### 7.2 Transpiled Python Output

```python
def cf_getVolunteerName(scope_manager, volunteerID, format="full"):
    q = db_query(
        datasource="myDSN",
        sql="SELECT firstName, lastName FROM volunteers WHERE id = :p1",
        params={"p1": int(volunteerID)}
    )

    if str(format).upper() == "FULL":
        return str(q[0]["firstName"]) + " " + str(q[0]["lastName"])
    else:
        return str(q[0]["lastName"])
```

### 7.3 Key Translation Rules

1. `<cffunction>` → Python `def` with a `scope_manager` parameter injected.
2. `<cfargument>` → Python parameters with defaults. `required="yes"` arguments have no default.
3. `<cfreturn>` → Python `return`.
4. `returntype` → Optional Python type hint (advisory, not enforced, matching ColdFusion's loose typing).
5. `access` attribute (`public`, `private`, `remote`) → Used for access control in the runtime, not a Python language feature. `remote` functions can be exposed as HTTP endpoints.

---

## 8. Security and Sandboxing

### 8.1 Allow-list Approach

The transpiler should only emit calls to approved Python modules and functions:

**Allowed:**
- All `cf_builtins` functions
- `datetime`, `math`, `re`, `string`, `json`, `hashlib`, `base64`, `uuid`
- Database access through the abstraction layer only
- Email through the abstraction layer only
- File operations through the sandboxed file layer only

**Blocked:**
- `os.system`, `subprocess`, `exec`, `eval` (Python-level)
- Direct `import` statements in transpiled code
- Any network access not through `<cfhttp>` abstraction
- `<cfexecute>` blocked by default (configurable override)
- `<cfregistry>` not implemented
- `<cfobject>` (Java/COM) not implemented

### 8.2 Input Sanitization

- All `<cfqueryparam>` tags must use parameterized queries (never string interpolation into SQL).
- `<cfoutput>` content should be HTML-escaped by default (Jinja2 does this natively with autoescaping).
- File upload paths must be validated against the sandbox root.

---

## 9. Application Lifecycle

ColdFusion applications have a lifecycle governed by `Application.cfm` (CF4/5) or `Application.cfc` (later versions).

### 9.1 Application.cfm

This file runs before every page request in the same directory or subdirectories. It typically contains `<cfapplication>` and session/application variable initialization. The transpiler should detect this file and generate equivalent Flask middleware or before-request hooks.

### 9.2 OnRequestEnd.cfm

Runs after every request. Generate an after-request hook.

### 9.3 Translation

```
Application.cfm    →  Flask @app.before_request handler
OnRequestEnd.cfm   →  Flask @app.after_request handler
```

---

## 10. Query Objects

ColdFusion's query objects are central to database-driven pages and need careful replication.

### 10.1 Required Behaviors

```python
class CFQuery:
    def __init__(self, columns, rows):
        self.columns = columns       # list of column names
        self.rows = rows             # list of dicts
        self.RecordCount = len(rows)
        self.ColumnList = ",".join(columns)
        self._current_row = 0       # for cfloop iteration

    def __getattr__(self, name):
        # When looping: return current row's column value
        # When accessed directly: return column as list
        ...

    def __getitem__(self, index):
        # 1-indexed row access
        return self.rows[index - 1]

    def __len__(self):
        return self.RecordCount

    def __iter__(self):
        # Support cfloop query iteration
        for i, row in enumerate(self.rows):
            self._current_row = i
            yield row
```

---

## 11. Configuration File

A single configuration file drives the runtime. Suggested format: `retro_fusion.toml`.

```toml
[app]
name = "CandlelineVolunteers"
session_management = true
session_timeout_minutes = 20
client_management = false

[datasources.myDSN]
driver = "sqlite"
database = "./data/volunteers.db"

[datasources.productionDB]
driver = "postgresql"
host = "db.example.com"
port = 5432
database = "candleline"
username = "app_user"
password = "env:DB_PASSWORD"

[email]
backend = "smtp"
host = "smtp.gmail.com"
port = 587
username = "env:EMAIL_USER"
password = "env:EMAIL_PASSWORD"
use_tls = true

[security]
sandbox_root = "./webroot"
allow_cfexecute = false
max_upload_size_mb = 10

[session]
store = "sqlite"  # or "memory", "redis"
cookie_name = "RETRO_CFID"
```

---

## 12. Implementation Phases

### Phase 1: Foundation
- CFML parser (tags + expression language)
- Core tag transpilation: `cfset`, `cfoutput`, `cfif`/`cfelseif`/`cfelse`, `cfloop`, `cfinclude`
- Variable scope manager (variables, url, form scopes)
- Basic Jinja2 output and Flask serving
- `#...#` expression interpolation to `{{ }}` conversion
- HTML passthrough

### Phase 2: Data Layer
- `<cfquery>` with parameterized queries via `<cfqueryparam>`
- `CFQuery` result object with full ColdFusion-compatible behavior
- `<cfinsert>`, `<cfupdate>`, `<cftransaction>`
- Datasource configuration
- Query-based `<cfloop>` iteration
- Query utility functions (`ValueList`, `QueryNew`, etc.)

### Phase 3: Built-in Functions
- Implement all string, numeric, date, list, array, and struct functions
- Register in Jinja2 global namespace
- Handle ColdFusion's loose type coercion throughout

### Phase 4: Email
- `<cfmail>` with SMTP backend
- `<cfmailparam>` for attachments
- `<cfmailpart>` for multipart messages
- Pluggable backend support (SendGrid, SES, etc.)

### Phase 5: Session, Application, and Auth
- Session scope with cookie-based ID
- Application scope
- `Application.cfm` / `OnRequestEnd.cfm` lifecycle
- `<cfcookie>`, `<cflock>`
- `<cflogin>` / `<cfloginuser>` / `<cflogout>`

### Phase 6: Functions and Components
- `<cffunction>` / `<cfargument>` / `<cfreturn>` transpilation to Python functions
- `<cfinvoke>` calling convention
- `<cfcomponent>` to Python class translation
- Custom tag support (`<cfmodule>`, custom tags directory)

### Phase 7: File, HTTP, and Utilities
- `<cffile>`, `<cfdirectory>` (sandboxed)
- `<cfhttp>` / `<cfhttpparam>`
- `<cflocation>`, `<cfheader>`, `<cfcontent>`
- `<cfdump>` debug output
- `<cftry>` / `<cfcatch>` / `<cfthrow>` error handling
- `<cflog>`, `<cfschedule>`

### Phase 8: Polish and Compatibility
- ColdFusion comment stripping
- `<cfform>` and form tags (generate HTML + JS validation)
- WDDX support (or JSON alternative)
- Edge case handling and comprehensive testing
- Documentation

---

## 13. Testing Strategy

Each phase should include tests at two levels:

1. **Parser tests:** Given CFML input, assert correct AST output.
2. **Transpiler tests:** Given CFML input, assert correct Jinja2/Python output.
3. **Integration tests:** Given CFML input, serve it and assert correct HTTP responses.

Maintain a library of sample `.cfm` files covering every tag and function. Include ColdFusion 4/5-era idioms specifically.

---

## 14. Open Questions and Decisions

1. **ColdFusion script syntax (`<cfscript>`):** CF5 introduced limited `<cfscript>` blocks (JavaScript-like syntax inside CFML). Support? Recommend yes, as authors may use it.
2. **Case sensitivity:** ColdFusion is case-insensitive for variable names and function names. The transpiler must normalize casing. Recommend lowercasing all identifiers internally.
3. **Error handling mode:** ColdFusion could show detailed errors or friendly error pages. Implement both modes via config.
4. **Custom tags directory:** Support a `/customtags/` directory convention. Each `.cfm` file in it becomes a callable tag.
5. **Client scope:** ColdFusion had a `CLIENT` scope that persisted across sessions (stored in registry or database). Low priority but worth noting.

---

## 15. Prior Art and References

- **BoxLang** (Ortus Solutions) — JVM-based language with a CFML transpiler. Closest existing project to this concept, but targets the JVM, not Python.
- **cf2ts** — ColdFusion to TypeScript transpiler on GitHub (partial implementation).
- **Lucee** — Open-source CFML engine (runs CFML natively on JVM). Could be used as a reference for expected behavior.
- **Adobe ColdFusion Documentation** — Canonical tag and function reference.
- **CFLib.org** — Community library of ColdFusion UDFs (useful for understanding common patterns).
