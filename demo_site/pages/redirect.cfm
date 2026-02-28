<cfinclude template="../includes/header.cfm">

<h2>Redirect Demo</h2>

<cfif IsDefined("url.go")>
<cflocation url="/index.cfm" addtoken="no">
</cfif>

<p>Click the link below to be redirected to the home page via cflocation:</p>
<p><a href="redirect.cfm?go=1">Click to redirect</a></p>

<p>If you see this page, the redirect has not fired yet (no "go" parameter).</p>

<cfinclude template="../includes/footer.cfm">
