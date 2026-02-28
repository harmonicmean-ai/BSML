<cfinclude template="../includes/header.cfm">

<h2>Edit Contact</h2>

<cfparam name="url.id" default="0">

<cfif cgi.REQUEST_METHOD EQ "POST">
<cfquery name="updateContact" datasource="demodb">
UPDATE contacts
SET first_name = <cfqueryparam value="#form.first_name#" cfsqltype="cf_sql_varchar">,
    last_name = <cfqueryparam value="#form.last_name#" cfsqltype="cf_sql_varchar">,
    email = <cfqueryparam value="#form.email#" cfsqltype="cf_sql_varchar">,
    phone = <cfqueryparam value="#form.phone#" cfsqltype="cf_sql_varchar">
WHERE id = <cfqueryparam value="#form.id#" cfsqltype="cf_sql_integer">
</cfquery>
<p>Contact updated!</p>
<p><a href="/pages/database_list.cfm">Back to List</a></p>
<cfelse>
<cfquery name="getContact" datasource="demodb">
SELECT id, first_name, last_name, email, phone
FROM contacts
WHERE id = <cfqueryparam value="#url.id#" cfsqltype="cf_sql_integer">
</cfquery>

<cfif getContact.RecordCount GT 0>
<cfoutput>
<form method="POST" action="/pages/database_edit.cfm">
<input type="hidden" name="id" value="#getContact.id#">
<p>First Name: <input type="text" name="first_name" value="#getContact.first_name#"></p>
<p>Last Name: <input type="text" name="last_name" value="#getContact.last_name#"></p>
<p>Email: <input type="text" name="email" value="#getContact.email#"></p>
<p>Phone: <input type="text" name="phone" value="#getContact.phone#"></p>
<p><input type="submit" value="Update Contact"></p>
</form>
</cfoutput>
<cfelse>
<p>Contact not found.</p>
</cfif>
</cfif>

<cfinclude template="../includes/footer.cfm">
