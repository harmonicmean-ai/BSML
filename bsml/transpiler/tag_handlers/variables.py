"""Tag handlers for variable tags: cfset, cfparam, cfdump, cfsavecontent."""


def register() -> None:
    """Variable tags are handled directly by code_gen.py visitor methods."""
    pass
