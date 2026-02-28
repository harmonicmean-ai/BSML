<cfinclude template="../includes/header.cfm">

<h2>Session Demo</h2>

<!--- Hit counter --->
<cfif IsDefined("session.hitCount")>
<cfset session.hitCount = session.hitCount + 1>
<cfelse>
<cfset session.hitCount = 1>
</cfif>

<cfoutput>
<h3>Session Hit Counter</h3>
<p>You have visited this page <strong>#session.hitCount#</strong> time(s) this session.</p>
<p>Session ID: #session.SESSIONID#</p>
</cfoutput>

<!--- Set/Get session variables --->
<h3>Session Variables</h3>
<cfif cgi.REQUEST_METHOD EQ "POST" AND IsDefined("form.varName")>
<cfset session[form.varName] = form.varValue>
<cfoutput><p>Set session.#form.varName# = "#form.varValue#"</p></cfoutput>
</cfif>

<form method="POST" action="/pages/session.cfm">
<p>Variable Name: <input type="text" name="varName" value="myVar"></p>
<p>Variable Value: <input type="text" name="varValue" value="Hello Session"></p>
<p><input type="submit" value="Set Session Variable"></p>
</form>

<cfinclude template="../includes/footer.cfm">
