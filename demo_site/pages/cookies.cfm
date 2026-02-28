<cfinclude template="../includes/header.cfm">

<h2>Cookies Demo</h2>

<!--- Set a cookie --->
<cfif cgi.REQUEST_METHOD EQ "POST" AND IsDefined("form.action")>
<cfif form.action EQ "set">
<cfcookie name="DEMO_COOKIE" value="#form.cookieValue#">
<p>Cookie set to: <cfoutput>#form.cookieValue#</cfoutput></p>
<cfelseif form.action EQ "delete">
<cfcookie name="DEMO_COOKIE" value="" expires="now">
<p>Cookie deleted.</p>
</cfif>
</cfif>

<!--- Read cookie --->
<h3>Current Cookie Value</h3>
<cfif IsDefined("cookie.DEMO_COOKIE")>
<cfoutput><p>DEMO_COOKIE = "#cookie.DEMO_COOKIE#"</p></cfoutput>
<cfelse>
<p>No DEMO_COOKIE set.</p>
</cfif>

<h3>Set Cookie</h3>
<form method="POST" action="/pages/cookies.cfm">
<input type="hidden" name="action" value="set">
<p>Cookie Value: <input type="text" name="cookieValue" value="Hello Cookie"></p>
<p><input type="submit" value="Set Cookie"></p>
</form>

<h3>Delete Cookie</h3>
<form method="POST" action="/pages/cookies.cfm">
<input type="hidden" name="action" value="delete">
<p><input type="submit" value="Delete Cookie"></p>
</form>

<cfinclude template="../includes/footer.cfm">
