"""Date/time built-in functions for ColdFusion compatibility (Phase 3)."""

import calendar
import time
from datetime import datetime, date, timedelta
from typing import Any

from bsml.builtins import register_builtin
from bsml.runtime.type_coercion import cf_to_number, cf_to_string


# ---------------------------------------------------------------------------
# CF day-of-week constants: Sunday=1 .. Saturday=7
# ---------------------------------------------------------------------------

_CF_DOW_NAMES: list[str] = [
    "", "Sunday", "Monday", "Tuesday", "Wednesday",
    "Thursday", "Friday", "Saturday",
]

_CF_MONTH_NAMES: list[str] = [
    "", "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _to_datetime(value: Any) -> datetime:
    """Coerce a CF value to a Python datetime.

    Accepts datetime objects directly, or strings in common CF formats.
    """
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day)
    s: str = cf_to_string(value).strip()
    # Try common formats
    formats: list[str] = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
        "%m/%d/%Y %H:%M:%S",
        "%m/%d/%Y %H:%M",
        "%m/%d/%Y",
        "%d-%b-%Y %H:%M:%S",
        "%d-%b-%Y",
        "%b %d, %Y %H:%M:%S",
        "%b %d, %Y",
        "%B %d, %Y %H:%M:%S",
        "%B %d, %Y",
        "%Y-%m-%dT%H:%M:%S",
        "%m/%d/%y",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    raise ValueError(f"Cannot parse '{s}' as a date/time value")


def _python_dow_to_cf(py_weekday: int) -> int:
    """Convert Python weekday (Mon=0..Sun=6) to CF day-of-week (Sun=1..Sat=7)."""
    return (py_weekday + 2) % 7 or 7


# ---------------------------------------------------------------------------
# Creation functions
# ---------------------------------------------------------------------------


def _cf_now() -> datetime:
    """CF Now() - returns the current date/time."""
    return datetime.now()


def _cf_create_date(year: Any, month: Any, day: Any) -> datetime:
    """CF CreateDate(year, month, day) - create a date value."""
    return datetime(
        int(cf_to_number(year)),
        int(cf_to_number(month)),
        int(cf_to_number(day)),
    )


def _cf_create_time(hour: Any, minute: Any, second: Any) -> datetime:
    """CF CreateTime(hour, minute, second) - create a time value (date defaults to Dec 30, 1899)."""
    return datetime(
        1899, 12, 30,
        int(cf_to_number(hour)),
        int(cf_to_number(minute)),
        int(cf_to_number(second)),
    )


def _cf_create_date_time(year: Any, month: Any, day: Any, hour: Any, minute: Any, second: Any) -> datetime:
    """CF CreateDateTime(year, month, day, hour, minute, second) - create a full datetime value."""
    return datetime(
        int(cf_to_number(year)),
        int(cf_to_number(month)),
        int(cf_to_number(day)),
        int(cf_to_number(hour)),
        int(cf_to_number(minute)),
        int(cf_to_number(second)),
    )


def _cf_create_odbc_date(dt: Any) -> str:
    """CF CreateODBCDate(date) - returns ODBC date literal string."""
    d: datetime = _to_datetime(dt)
    return "{d '" + d.strftime("%Y-%m-%d") + "'}"


def _cf_create_odbc_time(dt: Any) -> str:
    """CF CreateODBCTime(date) - returns ODBC time literal string."""
    d: datetime = _to_datetime(dt)
    return "{t '" + d.strftime("%H:%M:%S") + "'}"


def _cf_create_odbc_date_time(dt: Any) -> str:
    """CF CreateODBCDateTime(date) - returns ODBC timestamp literal string."""
    d: datetime = _to_datetime(dt)
    return "{ts '" + d.strftime("%Y-%m-%d %H:%M:%S") + "'}"


# ---------------------------------------------------------------------------
# Date formatting
# ---------------------------------------------------------------------------


def _apply_date_mask(dt: datetime, mask: str) -> str:
    """Apply a CF date-format mask to a datetime.

    CF mask tokens (order matters -- longest tokens first):
      dddd  = full day name
      ddd   = abbreviated day name
      dd    = zero-padded day of month
      d     = day of month
      mmmm  = full month name
      mmm   = abbreviated month name
      mm    = zero-padded month
      m     = month number
      yyyy  = 4-digit year
      yy    = 2-digit year
      hh    = zero-padded hour (12-hour)
      h     = hour (12-hour)
      HH    = zero-padded hour (24-hour)
      H     = hour (24-hour)
      nn    = zero-padded minute
      n     = minute
      ss    = zero-padded second
      s     = second
      l     = milliseconds
      tt    = AM/PM
      t     = A/P
      short / medium / long / full = predefined formats
    """
    # Predefined format keywords
    lower_mask: str = mask.lower().strip()
    if lower_mask == "short":
        return dt.strftime("%m/%d/%y")
    if lower_mask == "medium":
        return dt.strftime("%b %d, %Y")
    if lower_mask == "long":
        return dt.strftime("%B %d, %Y")
    if lower_mask == "full":
        return dt.strftime("%A, %B %d, %Y")

    # Token-based replacement.  We walk through the mask and replace tokens
    # from longest to shortest to avoid partial matches.
    result: str = ""
    i: int = 0
    while i < len(mask):
        # Try each token length from longest to shortest
        matched: bool = False
        for token, replacement in _DATE_TOKENS:
            if mask[i:i + len(token)].lower() == token.lower():
                # Preserve the case sensitivity of certain tokens
                result += replacement(dt)
                i += len(token)
                matched = True
                break
        if not matched:
            result += mask[i]
            i += 1
    return result


def _tok_dddd(dt: datetime) -> str:
    return _CF_DOW_NAMES[_python_dow_to_cf(dt.weekday())]


def _tok_ddd(dt: datetime) -> str:
    return _CF_DOW_NAMES[_python_dow_to_cf(dt.weekday())][:3]


def _tok_dd(dt: datetime) -> str:
    return f"{dt.day:02d}"


def _tok_d(dt: datetime) -> str:
    return str(dt.day)


def _tok_mmmm(dt: datetime) -> str:
    return _CF_MONTH_NAMES[dt.month]


def _tok_mmm(dt: datetime) -> str:
    return _CF_MONTH_NAMES[dt.month][:3]


def _tok_mm(dt: datetime) -> str:
    return f"{dt.month:02d}"


def _tok_m(dt: datetime) -> str:
    return str(dt.month)


def _tok_yyyy(dt: datetime) -> str:
    return f"{dt.year:04d}"


def _tok_yy(dt: datetime) -> str:
    return f"{dt.year % 100:02d}"


def _tok_hh(dt: datetime) -> str:
    h: int = dt.hour % 12 or 12
    return f"{h:02d}"


def _tok_h(dt: datetime) -> str:
    h: int = dt.hour % 12 or 12
    return str(h)


def _tok_HH(dt: datetime) -> str:
    return f"{dt.hour:02d}"


def _tok_H(dt: datetime) -> str:
    return str(dt.hour)


def _tok_nn(dt: datetime) -> str:
    return f"{dt.minute:02d}"


def _tok_n(dt: datetime) -> str:
    return str(dt.minute)


def _tok_ss(dt: datetime) -> str:
    return f"{dt.second:02d}"


def _tok_s(dt: datetime) -> str:
    return str(dt.second)


def _tok_l(dt: datetime) -> str:
    return f"{dt.microsecond // 1000:03d}"


def _tok_tt(dt: datetime) -> str:
    return "AM" if dt.hour < 12 else "PM"


def _tok_t(dt: datetime) -> str:
    return "A" if dt.hour < 12 else "P"


# Token table: (token_string, callable) -- ordered longest first
_DATE_TOKENS: list[tuple[str, Any]] = [
    ("dddd", _tok_dddd),
    ("ddd", _tok_ddd),
    ("dd", _tok_dd),
    ("d", _tok_d),
    ("mmmm", _tok_mmmm),
    ("mmm", _tok_mmm),
    ("mm", _tok_mm),
    ("m", _tok_m),
    ("yyyy", _tok_yyyy),
    ("yy", _tok_yy),
    ("HH", _tok_HH),
    ("H", _tok_H),
    ("hh", _tok_hh),
    ("h", _tok_h),
    ("nn", _tok_nn),
    ("n", _tok_n),
    ("ss", _tok_ss),
    ("s", _tok_s),
    ("l", _tok_l),
    ("tt", _tok_tt),
    ("t", _tok_t),
]


def _cf_date_format(dt: Any, mask: Any = "dd-mmm-yy") -> str:
    """CF DateFormat(date[, mask]) - format a date value using a CF date mask."""
    d: datetime = _to_datetime(dt)
    m: str = cf_to_string(mask)
    return _apply_date_mask(d, m)


def _cf_time_format(dt: Any, mask: Any = "hh:nn tt") -> str:
    """CF TimeFormat(date[, mask]) - format the time portion using a CF time mask."""
    d: datetime = _to_datetime(dt)
    m: str = cf_to_string(mask)
    return _apply_date_mask(d, m)


def _cf_ls_date_format(dt: Any, mask: Any = "dd-mmm-yy") -> str:
    """CF LSDateFormat(date[, mask]) - locale-sensitive date format. Simplified to delegate to DateFormat."""
    return _cf_date_format(dt, mask)


def _cf_ls_time_format(dt: Any, mask: Any = "hh:nn tt") -> str:
    """CF LSTimeFormat(date[, mask]) - locale-sensitive time format. Simplified to delegate to TimeFormat."""
    return _cf_time_format(dt, mask)


# ---------------------------------------------------------------------------
# Date arithmetic
# ---------------------------------------------------------------------------


def _cf_date_add(datepart: Any, number: Any, dt: Any) -> datetime:
    """CF DateAdd(datepart, number, date) - add an interval to a date.

    datepart: yyyy/q/m/d/w/ww/h/n/s/l
    """
    dp: str = cf_to_string(datepart).lower()
    n: int = int(cf_to_number(number))
    d: datetime = _to_datetime(dt)

    if dp in ("yyyy", "y"):
        # Add years -- handle leap-year edge cases
        new_year: int = d.year + n
        new_day: int = min(d.day, calendar.monthrange(new_year, d.month)[1])
        return d.replace(year=new_year, day=new_day)
    elif dp == "q":
        # Quarters = 3 months
        return _cf_date_add("m", n * 3, d)
    elif dp == "m":
        total_months: int = d.month - 1 + n
        new_year2: int = d.year + total_months // 12
        new_month: int = total_months % 12 + 1
        new_day2: int = min(d.day, calendar.monthrange(new_year2, new_month)[1])
        return d.replace(year=new_year2, month=new_month, day=new_day2)
    elif dp in ("d", "w", "y"):
        return d + timedelta(days=n)
    elif dp == "ww":
        return d + timedelta(weeks=n)
    elif dp == "h":
        return d + timedelta(hours=n)
    elif dp == "n":
        return d + timedelta(minutes=n)
    elif dp == "s":
        return d + timedelta(seconds=n)
    elif dp == "l":
        return d + timedelta(milliseconds=n)
    else:
        raise ValueError(f"DateAdd(): unknown datepart '{dp}'")


def _cf_date_diff(datepart: Any, date1: Any, date2: Any) -> int:
    """CF DateDiff(datepart, date1, date2) - difference between two dates.

    Returns date2 - date1 in the specified unit.
    """
    dp: str = cf_to_string(datepart).lower()
    d1: datetime = _to_datetime(date1)
    d2: datetime = _to_datetime(date2)

    if dp in ("yyyy", "y"):
        return d2.year - d1.year
    elif dp == "q":
        year_diff: int = d2.year - d1.year
        quarter_diff: int = (d2.month - 1) // 3 - (d1.month - 1) // 3
        return year_diff * 4 + quarter_diff
    elif dp == "m":
        return (d2.year - d1.year) * 12 + (d2.month - d1.month)
    elif dp in ("d", "w"):
        delta: timedelta = d2 - d1
        return delta.days
    elif dp == "ww":
        delta2: timedelta = d2 - d1
        return delta2.days // 7
    elif dp == "h":
        delta3: timedelta = d2 - d1
        return int(delta3.total_seconds() // 3600)
    elif dp == "n":
        delta4: timedelta = d2 - d1
        return int(delta4.total_seconds() // 60)
    elif dp == "s":
        delta5: timedelta = d2 - d1
        return int(delta5.total_seconds())
    else:
        raise ValueError(f"DateDiff(): unknown datepart '{dp}'")


def _cf_date_part(datepart: Any, dt: Any) -> int:
    """CF DatePart(datepart, date) - extract a part of a date."""
    dp: str = cf_to_string(datepart).lower()
    d: datetime = _to_datetime(dt)

    if dp in ("yyyy", "y"):
        return d.year
    elif dp == "q":
        return (d.month - 1) // 3 + 1
    elif dp == "m":
        return d.month
    elif dp == "d":
        return d.day
    elif dp == "w":
        return _python_dow_to_cf(d.weekday())
    elif dp == "ww":
        return d.isocalendar()[1]
    elif dp == "h":
        return d.hour
    elif dp == "n":
        return d.minute
    elif dp == "s":
        return d.second
    else:
        raise ValueError(f"DatePart(): unknown datepart '{dp}'")


def _cf_date_compare(date1: Any, date2: Any, datepart: Any = "s") -> int:
    """CF DateCompare(date1, date2[, datepart]) - compare two dates. Returns -1, 0, or 1."""
    dp: str = cf_to_string(datepart).lower()
    d1: datetime = _to_datetime(date1)
    d2: datetime = _to_datetime(date2)

    # Truncate to the specified precision
    if dp == "s":
        d1 = d1.replace(microsecond=0)
        d2 = d2.replace(microsecond=0)
    elif dp == "n":
        d1 = d1.replace(second=0, microsecond=0)
        d2 = d2.replace(second=0, microsecond=0)
    elif dp == "h":
        d1 = d1.replace(minute=0, second=0, microsecond=0)
        d2 = d2.replace(minute=0, second=0, microsecond=0)
    elif dp == "d":
        d1 = d1.replace(hour=0, minute=0, second=0, microsecond=0)
        d2 = d2.replace(hour=0, minute=0, second=0, microsecond=0)
    elif dp == "m":
        d1 = d1.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        d2 = d2.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    elif dp in ("yyyy", "y"):
        d1 = d1.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        d2 = d2.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)

    if d1 < d2:
        return -1
    elif d1 > d2:
        return 1
    return 0


# ---------------------------------------------------------------------------
# Date component accessors
# ---------------------------------------------------------------------------


def _cf_day(dt: Any) -> int:
    """CF Day(date) - returns the day of the month."""
    return _to_datetime(dt).day


def _cf_day_of_week(dt: Any) -> int:
    """CF DayOfWeek(date) - returns CF day of week (Sunday=1..Saturday=7)."""
    return _python_dow_to_cf(_to_datetime(dt).weekday())


def _cf_day_of_week_as_string(day_number: Any) -> str:
    """CF DayOfWeekAsString(day_number) - returns day name for CF day number (1=Sunday)."""
    n: int = int(cf_to_number(day_number))
    if n < 1 or n > 7:
        raise ValueError(f"DayOfWeekAsString(): day number {n} must be 1-7")
    return _CF_DOW_NAMES[n]


def _cf_day_of_year(dt: Any) -> int:
    """CF DayOfYear(date) - returns the day of the year (1-366)."""
    return _to_datetime(dt).timetuple().tm_yday


def _cf_days_in_month(dt: Any) -> int:
    """CF DaysInMonth(date) - returns the number of days in the month."""
    d: datetime = _to_datetime(dt)
    return calendar.monthrange(d.year, d.month)[1]


def _cf_days_in_year(dt: Any) -> int:
    """CF DaysInYear(date) - returns 365 or 366."""
    d: datetime = _to_datetime(dt)
    return 366 if calendar.isleap(d.year) else 365


def _cf_month(dt: Any) -> int:
    """CF Month(date) - returns the month number (1-12)."""
    return _to_datetime(dt).month


def _cf_month_as_string(month_number: Any) -> str:
    """CF MonthAsString(month_number) - returns the month name."""
    n: int = int(cf_to_number(month_number))
    if n < 1 or n > 12:
        raise ValueError(f"MonthAsString(): month number {n} must be 1-12")
    return _CF_MONTH_NAMES[n]


def _cf_quarter(dt: Any) -> int:
    """CF Quarter(date) - returns the quarter (1-4)."""
    return (_to_datetime(dt).month - 1) // 3 + 1


def _cf_week(dt: Any) -> int:
    """CF Week(date) - returns the ISO week number."""
    return _to_datetime(dt).isocalendar()[1]


def _cf_year(dt: Any) -> int:
    """CF Year(date) - returns the year."""
    return _to_datetime(dt).year


def _cf_hour(dt: Any) -> int:
    """CF Hour(date) - returns the hour (0-23)."""
    return _to_datetime(dt).hour


def _cf_minute(dt: Any) -> int:
    """CF Minute(date) - returns the minute (0-59)."""
    return _to_datetime(dt).minute


def _cf_second(dt: Any) -> int:
    """CF Second(date) - returns the second (0-59)."""
    return _to_datetime(dt).second


# ---------------------------------------------------------------------------
# Date validation / parsing
# ---------------------------------------------------------------------------


def _cf_is_date(value: Any) -> bool:
    """CF IsDate(value) - returns True if the value can be parsed as a date."""
    if isinstance(value, (datetime, date)):
        return True
    try:
        _to_datetime(value)
        return True
    except (ValueError, TypeError):
        return False


def _cf_is_numeric_date(value: Any) -> bool:
    """CF IsNumericDate(value) - returns True if value is a numeric representation of a date."""
    try:
        n: float | int = cf_to_number(value)
        return isinstance(n, (int, float)) and n > 0
    except (ValueError, TypeError):
        return False


def _cf_parse_date_time(value: Any, pop: Any = "standard") -> datetime:
    """CF ParseDateTime(string[, pop]) - parse a date/time string.

    pop (population) is 'standard' or 'pop' -- simplified to always use standard parsing.
    """
    return _to_datetime(value)


def _cf_get_tick_count() -> int:
    """CF GetTickCount() - returns milliseconds since some reference point."""
    return int(time.time() * 1000)


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------


def register() -> None:
    """Register all date/time built-in functions."""
    # Creation
    register_builtin("NOW", _cf_now)
    register_builtin("CREATEDATE", _cf_create_date)
    register_builtin("CREATETIME", _cf_create_time)
    register_builtin("CREATEDATETIME", _cf_create_date_time)
    register_builtin("CREATEODBCDATE", _cf_create_odbc_date)
    register_builtin("CREATEODBCTIME", _cf_create_odbc_time)
    register_builtin("CREATEODBCDATETIME", _cf_create_odbc_date_time)

    # Formatting
    register_builtin("DATEFORMAT", _cf_date_format)
    register_builtin("TIMEFORMAT", _cf_time_format)
    register_builtin("LSDATEFORMAT", _cf_ls_date_format)
    register_builtin("LSTIMEFORMAT", _cf_ls_time_format)

    # Arithmetic
    register_builtin("DATEADD", _cf_date_add)
    register_builtin("DATEDIFF", _cf_date_diff)
    register_builtin("DATEPART", _cf_date_part)
    register_builtin("DATECOMPARE", _cf_date_compare)

    # Component accessors
    register_builtin("DAY", _cf_day)
    register_builtin("DAYOFWEEK", _cf_day_of_week)
    register_builtin("DAYOFWEEKASSTRING", _cf_day_of_week_as_string)
    register_builtin("DAYOFYEAR", _cf_day_of_year)
    register_builtin("DAYSINMONTH", _cf_days_in_month)
    register_builtin("DAYSINYEAR", _cf_days_in_year)
    register_builtin("MONTH", _cf_month)
    register_builtin("MONTHASSTRING", _cf_month_as_string)
    register_builtin("QUARTER", _cf_quarter)
    register_builtin("WEEK", _cf_week)
    register_builtin("YEAR", _cf_year)
    register_builtin("HOUR", _cf_hour)
    register_builtin("MINUTE", _cf_minute)
    register_builtin("SECOND", _cf_second)

    # Validation / parsing
    register_builtin("ISDATE", _cf_is_date)
    register_builtin("ISNUMERICDATE", _cf_is_numeric_date)
    register_builtin("PARSEDATETIME", _cf_parse_date_time)
    register_builtin("GETTICKCOUNT", _cf_get_tick_count)
