<cfinclude template="includes/header.cfm">

<h2>Database Setup</h2>

<cfquery name="createContacts" datasource="demodb">
CREATE TABLE IF NOT EXISTS contacts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    email VARCHAR(200),
    phone VARCHAR(50),
    created_date DATETIME DEFAULT CURRENT_TIMESTAMP
)
</cfquery>

<cfquery name="createCategories" datasource="demodb">
CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100)
)
</cfquery>

<p>Tables created successfully.</p>

<!--- Seed contacts --->
<cfquery name="checkContacts" datasource="demodb">
SELECT COUNT(*) as cnt FROM contacts
</cfquery>

<cfif checkContacts.cnt EQ 0>
<cfquery name="seed1" datasource="demodb">
INSERT INTO contacts (first_name, last_name, email, phone) VALUES ('John', 'Doe', 'john@example.com', '555-0101')
</cfquery>
<cfquery name="seed2" datasource="demodb">
INSERT INTO contacts (first_name, last_name, email, phone) VALUES ('Jane', 'Smith', 'jane@example.com', '555-0102')
</cfquery>
<cfquery name="seed3" datasource="demodb">
INSERT INTO contacts (first_name, last_name, email, phone) VALUES ('Bob', 'Wilson', 'bob@example.com', '555-0103')
</cfquery>
<cfquery name="seed4" datasource="demodb">
INSERT INTO contacts (first_name, last_name, email, phone) VALUES ('Alice', 'Brown', 'alice@example.com', '555-0104')
</cfquery>
<cfquery name="seed5" datasource="demodb">
INSERT INTO contacts (first_name, last_name, email, phone) VALUES ('Charlie', 'Davis', 'charlie@example.com', '555-0105')
</cfquery>
<p>Seeded 5 contacts.</p>
<cfelse>
<p>Contacts already exist (count: <cfoutput>#checkContacts.cnt#</cfoutput>).</p>
</cfif>

<!--- Seed categories --->
<cfquery name="checkCategories" datasource="demodb">
SELECT COUNT(*) as cnt FROM categories
</cfquery>

<cfif checkCategories.cnt EQ 0>
<cfquery name="seedCat1" datasource="demodb">
INSERT INTO categories (name) VALUES ('Business')
</cfquery>
<cfquery name="seedCat2" datasource="demodb">
INSERT INTO categories (name) VALUES ('Personal')
</cfquery>
<cfquery name="seedCat3" datasource="demodb">
INSERT INTO categories (name) VALUES ('Other')
</cfquery>
<p>Seeded 3 categories.</p>
<cfelse>
<p>Categories already exist (count: <cfoutput>#checkCategories.cnt#</cfoutput>).</p>
</cfif>

<p><a href="/index.cfm">Back to Home</a></p>

<cfinclude template="includes/footer.cfm">
