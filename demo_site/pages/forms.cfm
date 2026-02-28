<cfinclude template="../includes/header.cfm">

<h2>Forms Demo</h2>

<cfif IsDefined("form.submitted")>
<h3>Form Results</h3>
<cfoutput>
<p>Name: #form.username#</p>
<p>Email: #form.email#</p>
<p>Category: #form.category#</p>
<p>Message: #form.message#</p>
</cfoutput>
</cfif>

<h3>Contact Form</h3>

<!--- Load categories for dropdown --->
<cftry>
<cfquery name="getCategories" datasource="demoDB">
SELECT id, name FROM categories ORDER BY name
</cfquery>

<cfcatch type="any">
<!--- If DB not available, create a manual query --->
<cfset getCategories = QueryNew("id,name")>
</cfcatch>
</cftry>

<form method="post" action="forms.cfm">
<input type="hidden" name="submitted" value="1">

<p>
<label>Name:</label><br>
<input type="text" name="username" value="">
</p>

<p>
<label>Email:</label><br>
<input type="text" name="email" value="">
</p>

<p>
<label>Category:</label><br>
<select name="category">
<option value="">-- Select --</option>
<cfoutput query="getCategories">
<option value="#id#">#name#</option>
</cfoutput>
</select>
</p>

<p>
<label>Message:</label><br>
<textarea name="message" rows="4" cols="40"></textarea>
</p>

<p>
<input type="submit" value="Submit">
</p>
</form>

<cfinclude template="../includes/footer.cfm">
