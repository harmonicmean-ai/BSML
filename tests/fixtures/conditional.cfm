<cfset score = 85>
<cfif score GTE 90>
<p>Grade: A</p>
<cfelseif score GTE 80>
<p>Grade: B</p>
<cfelseif score GTE 70>
<p>Grade: C</p>
<cfelse>
<p>Grade: F</p>
</cfif>
