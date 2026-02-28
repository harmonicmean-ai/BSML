<cfinclude template="../includes/header.cfm">

<h2>Dump Demo</h2>

<!--- Struct dump --->
<h3>Struct</h3>
<cfset person = StructNew()>
<cfset StructInsert(person, "name", "John Doe")>
<cfset StructInsert(person, "age", 30)>
<cfset StructInsert(person, "active", true)>
<cfdump var="#person#" label="Person Struct">

<!--- Array dump --->
<h3>Array</h3>
<cfset colors = ArrayNew(1)>
<cfset ArrayAppend(colors, "red")>
<cfset ArrayAppend(colors, "green")>
<cfset ArrayAppend(colors, "blue")>
<cfdump var="#colors#" label="Colors Array">

<!--- Nested data --->
<h3>Nested Data</h3>
<cfset company = StructNew()>
<cfset company.name = "Acme Corp">
<cfset company.employees = ArrayNew(1)>
<cfset emp1 = StructNew()>
<cfset emp1.name = "Alice">
<cfset emp1.role = "Developer">
<cfset ArrayAppend(company.employees, emp1)>
<cfset emp2 = StructNew()>
<cfset emp2.name = "Bob">
<cfset emp2.role = "Designer">
<cfset ArrayAppend(company.employees, emp2)>
<cfdump var="#company#" label="Company">

<cfinclude template="../includes/footer.cfm">
