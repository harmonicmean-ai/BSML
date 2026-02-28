<cfinclude template="../includes/header.cfm">

<h2>Functions Demo</h2>

<!--- Simple function --->
<h3>Simple Function</h3>
<cffunction name="greet" returntype="string" access="public">
<cfargument name="name" type="string" required="yes">
<cfreturn "Hello, " & arguments.name & "!">
</cffunction>

<cfset result = greet(name="World")>
<cfoutput><p>#result#</p></cfoutput>

<!--- Function with default argument --->
<h3>Function with Default Argument</h3>
<cffunction name="add" returntype="numeric" access="public">
<cfargument name="a" type="numeric" required="yes">
<cfargument name="b" type="numeric" required="no" default="10">
<cfreturn arguments.a + arguments.b>
</cffunction>

<cfset sum1 = add(a=5, b=3)>
<cfset sum2 = add(a=5)>
<cfoutput>
<p>add(5, 3) = #sum1#</p>
<p>add(5) = #sum2# (default b=10)</p>
</cfoutput>

<!--- Function with output --->
<h3>Function with Output</h3>
<cffunction name="printList" returntype="void" access="public">
<cfargument name="items" type="string" required="yes">
<cfoutput><ul></cfoutput>
<cfloop list="#arguments.items#" index="item">
<cfoutput><li>#item#</li></cfoutput>
</cfloop>
<cfoutput></ul></cfoutput>
</cffunction>

<cfset printList(items="Red,Green,Blue")>

<cfinclude template="../includes/footer.cfm">
