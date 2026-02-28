<cfinclude template="../includes/header.cfm">

<h2>Transaction Demo</h2>

<cftry>
<cftransaction>
<cfquery name="insertContact" datasource="demoDB">
INSERT INTO contacts (first_name, last_name, email, phone)
VALUES (
<cfqueryparam value="Transaction" cfsqltype="cf_sql_varchar">,
<cfqueryparam value="Test" cfsqltype="cf_sql_varchar">,
<cfqueryparam value="transaction@test.com" cfsqltype="cf_sql_varchar">,
<cfqueryparam value="555-0000" cfsqltype="cf_sql_varchar">
)
</cfquery>

<cfquery name="insertCategory" datasource="demoDB">
INSERT INTO categories (name)
VALUES (<cfqueryparam value="Transaction Category" cfsqltype="cf_sql_varchar">)
</cfquery>
</cftransaction>

<p>Transaction committed successfully! Both a contact and a category were inserted atomically.</p>

<cfcatch type="any">
<cfoutput>
<p>Transaction error: #cfcatch.MESSAGE#</p>
</cfoutput>
</cfcatch>
</cftry>

<!--- Show what was inserted --->
<h3>Contacts</h3>
<cfquery name="getContacts" datasource="demoDB">
SELECT id, first_name, last_name, email FROM contacts ORDER BY id DESC
</cfquery>
<cfoutput query="getContacts">
<p>#id# - #first_name# #last_name# (#email#)</p>
</cfoutput>

<h3>Categories</h3>
<cfquery name="getCategories" datasource="demoDB">
SELECT id, name FROM categories ORDER BY id DESC
</cfquery>
<cfoutput query="getCategories">
<p>#id# - #name#</p>
</cfoutput>

<cfinclude template="../includes/footer.cfm">
