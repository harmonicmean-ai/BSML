<cfinclude template="../includes/header.cfm">

<h2>Loops Demo</h2>

<!--- Index loop --->
<h3>Index Loop (1 to 5)</h3>
<cfloop index="i" from="1" to="5">
<cfoutput><p>Iteration #i#</p></cfoutput>
</cfloop>

<!--- Index loop with step --->
<h3>Index Loop with Step (0 to 20, step 5)</h3>
<cfloop index="i" from="0" to="20" step="5">
<cfoutput><p>Value: #i#</p></cfoutput>
</cfloop>

<!--- List loop --->
<h3>List Loop</h3>
<cfset fruits = "apple,banana,cherry,date,elderberry">
<cfloop list="#fruits#" index="fruit">
<cfoutput><p>Fruit: #fruit#</p></cfoutput>
</cfloop>

<!--- List loop with custom delimiter --->
<h3>List Loop (pipe delimiter)</h3>
<cfset colors = "red|green|blue|yellow">
<cfloop list="#colors#" index="color" delimiters="|">
<cfoutput><p>Color: #color#</p></cfoutput>
</cfloop>

<!--- Condition loop --->
<h3>Condition Loop (while)</h3>
<cfset counter = 1>
<cfloop condition="counter LTE 5">
<cfoutput><p>Counter: #counter#</p></cfoutput>
<cfset counter = counter + 1>
</cfloop>

<!--- Break in loop --->
<h3>Loop with Break</h3>
<cfloop index="i" from="1" to="10">
<cfif i GT 3>
<cfbreak>
</cfif>
<cfoutput><p>Before break: #i#</p></cfoutput>
</cfloop>

<cfinclude template="../includes/footer.cfm">
