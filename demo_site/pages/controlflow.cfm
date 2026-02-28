<cfinclude template="../includes/header.cfm">

<h2>Control Flow Demo</h2>

<!--- cfif / cfelseif / cfelse --->
<h3>cfif / cfelseif / cfelse</h3>
<cfset score = 85>
<cfoutput><p>Score: #score#</p></cfoutput>

<cfif score GTE 90>
<p>Grade: A</p>
<cfelseif score GTE 80>
<p>Grade: B</p>
<cfelseif score GTE 70>
<p>Grade: C</p>
<cfelse>
<p>Grade: F</p>
</cfif>

<!--- Nested cfif --->
<h3>Nested Conditions</h3>
<cfset animal = "dog">
<cfset size = "large">

<cfif animal EQ "dog">
<cfif size EQ "large">
<p>Big dog!</p>
<cfelse>
<p>Small dog!</p>
</cfif>
<cfelse>
<p>Not a dog.</p>
</cfif>

<!--- cfswitch --->
<h3>cfswitch / cfcase</h3>
<cfset day = "Monday">
<cfoutput><p>Day: #day#</p></cfoutput>

<cfswitch expression="#day#">
<cfcase value="Monday">
<p>Start of the work week.</p>
</cfcase>
<cfcase value="Friday">
<p>TGIF!</p>
</cfcase>
<cfdefaultcase>
<p>Just another day.</p>
</cfdefaultcase>
</cfswitch>

<!--- Boolean operators --->
<h3>Boolean Operators</h3>
<cfset x = 5>
<cfset y = 10>

<cfif x GT 0 AND y GT 0>
<p>Both x and y are positive.</p>
</cfif>

<cfif x GT 100 OR y GT 5>
<p>At least one condition is true (y > 5).</p>
</cfif>

<cfif NOT (x EQ y)>
<p>x is not equal to y.</p>
</cfif>

<cfinclude template="../includes/footer.cfm">
