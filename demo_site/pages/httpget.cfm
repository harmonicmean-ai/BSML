<cfinclude template="../includes/header.cfm">

<h2>HTTP GET Demo</h2>

<h3>Fetching a Public API</h3>
<cftry>
<cfhttp url="https://httpbin.org/get" method="GET" result="httpResult">
<cfhttpparam type="header" name="Accept" value="application/json">
</cfhttp>

<cfoutput>
<p>Status Code: #httpResult.StatusCode#</p>
<p>MIME Type: #httpResult.MimeType#</p>
<h4>Response Body:</h4>
<pre>#HTMLEditFormat(httpResult.FileContent)#</pre>
</cfoutput>

<cfcatch type="any">
<cfoutput>
<p>HTTP error: #cfcatch.MESSAGE#</p>
<p>(HTTP requests require the 'requests' library to be installed.)</p>
</cfoutput>
</cfcatch>
</cftry>

<cfinclude template="../includes/footer.cfm">
