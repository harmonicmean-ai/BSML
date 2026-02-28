<cfinclude template="../includes/header.cfm">

<h2>Email Demo</h2>

<cfif IsDefined("form.send")>
<cftry>
<cfmail to="#form.to_address#" from="demo@bsml-app.local" subject="BSML Test Email">
Hello from BSML!

This is a test email sent from the BSML demo site.
The current time is: <cfoutput>#Now()#</cfoutput>
</cfmail>

<cfoutput>
<p>Email sent successfully to #form.to_address#!</p>
</cfoutput>

<cfcatch type="any">
<cfoutput>
<p>Email error: #cfcatch.MESSAGE#</p>
<p>(This is expected if no SMTP server is configured.)</p>
</cfoutput>
</cfcatch>
</cftry>
</cfif>

<h3>Send a Test Email</h3>
<form method="post" action="">
<p>
<label>To Address:</label><br>
<input type="text" name="to_address" value="test@example.com">
</p>
<p>
<input type="submit" name="send" value="Send Email">
</p>
</form>

<cfinclude template="../includes/footer.cfm">
