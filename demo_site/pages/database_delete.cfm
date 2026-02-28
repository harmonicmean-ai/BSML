<cfinclude template="../includes/header.cfm">

<h2>Delete Contact</h2>

<cfparam name="url.id" default="0">

<cfif IsDefined("url.confirm") AND url.confirm EQ "yes">
<cfquery name="deleteContact" datasource="demodb">
DELETE FROM contacts
WHERE id = <cfqueryparam value="#url.id#" cfsqltype="cf_sql_integer">
</cfquery>
<p>Contact deleted.</p>
<p><a href="/pages/database_list.cfm">Back to List</a></p>
<cfelse>
<cfquery name="getContact" datasource="demodb">
SELECT id, first_name, last_name, email
FROM contacts
WHERE id = <cfqueryparam value="#url.id#" cfsqltype="cf_sql_integer">
</cfquery>

<cfif getContact.RecordCount GT 0>
<cfoutput>
<p>Are you sure you want to delete #getContact.first_name# #getContact.last_name# (#getContact.email#)?</p>
<p>
<a href="/pages/database_delete.cfm?id=#getContact.id#&confirm=yes">Yes, Delete</a> |
<a href="/pages/database_list.cfm">Cancel</a>
</p>
</cfoutput>
<cfelse>
<p>Contact not found.</p>
</cfif>
</cfif>

<cfinclude template="../includes/footer.cfm">
