<cfinclude template="../includes/header.cfm">

<h2>Error Handling Demo</h2>

<!--- Basic try/catch --->
<h3>Basic Try/Catch</h3>
<cftry>
<cfset result = 10 / 0>
<cfcatch type="any">
<cfoutput>
<p>Caught an error!</p>
<p>Type: #cfcatch.TYPE#</p>
<p>Message: #cfcatch.MESSAGE#</p>
</cfoutput>
</cfcatch>
</cftry>

<!--- cfthrow --->
<h3>cfthrow</h3>
<cftry>
<cfthrow message="This is a custom error" type="CustomError" detail="Some detail here">
<cfcatch type="any">
<cfoutput>
<p>Caught thrown error!</p>
<p>Type: #cfcatch.TYPE#</p>
<p>Message: #cfcatch.MESSAGE#</p>
</cfoutput>
</cfcatch>
</cftry>

<!--- Nested try/catch --->
<h3>Nested Try/Catch</h3>
<cftry>
<p>Outer try block...</p>
<cftry>
<cfthrow message="Inner error">
<cfcatch type="any">
<p>Inner catch handled it.</p>
</cfcatch>
</cftry>
<p>Outer try continues after inner catch.</p>
<cfcatch type="any">
<p>This should not appear.</p>
</cfcatch>
</cftry>

<cfinclude template="../includes/footer.cfm">
