<cfinclude template="../includes/header.cfm">

<h2>Database List Demo</h2>

<cfquery name="getContacts" datasource="demodb">
SELECT id, first_name, last_name, email, phone, created_date
FROM contacts
ORDER BY last_name, first_name
</cfquery>

<p>Total contacts: <cfoutput>#getContacts.RecordCount#</cfoutput></p>

<table border="1" cellpadding="5" cellspacing="0">
<tr>
<th>ID</th>
<th>First Name</th>
<th>Last Name</th>
<th>Email</th>
<th>Phone</th>
<th>Actions</th>
</tr>
<cfoutput query="getContacts">
<tr>
<td>#id#</td>
<td>#first_name#</td>
<td>#last_name#</td>
<td>#email#</td>
<td>#phone#</td>
<td>
<a href="/pages/database_edit.cfm?id=#id#">Edit</a> |
<a href="/pages/database_delete.cfm?id=#id#">Delete</a>
</td>
</tr>
</cfoutput>
</table>

<p><a href="/pages/database_create.cfm">Add New Contact</a></p>

<cfinclude template="../includes/footer.cfm">
