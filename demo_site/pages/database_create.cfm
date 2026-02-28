<cfinclude template="../includes/header.cfm">

<h2>Add New Contact</h2>

<cfif cgi.REQUEST_METHOD EQ "POST">
<cfquery name="insertContact" datasource="demodb">
INSERT INTO contacts (first_name, last_name, email, phone)
VALUES (
<cfqueryparam value="#form.first_name#" cfsqltype="cf_sql_varchar">,
<cfqueryparam value="#form.last_name#" cfsqltype="cf_sql_varchar">,
<cfqueryparam value="#form.email#" cfsqltype="cf_sql_varchar">,
<cfqueryparam value="#form.phone#" cfsqltype="cf_sql_varchar">
)
</cfquery>
<p>Contact added successfully!</p>
<p><a href="/pages/database_list.cfm">Back to List</a></p>
<cfelse>
<form method="POST" action="/pages/database_create.cfm">
<p>First Name: <input type="text" name="first_name"></p>
<p>Last Name: <input type="text" name="last_name"></p>
<p>Email: <input type="text" name="email"></p>
<p>Phone: <input type="text" name="phone"></p>
<p><input type="submit" value="Add Contact"></p>
</form>
</cfif>

<cfinclude template="../includes/footer.cfm">
