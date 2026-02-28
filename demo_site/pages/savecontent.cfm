<cfinclude template="../includes/header.cfm">

<h2>SaveContent Demo</h2>

<h3>Capturing Output</h3>
<cfsavecontent variable="captured">
<ul>
<cfloop index="i" from="1" to="5">
<cfoutput><li>Item #i#</li></cfoutput>
</cfloop>
</ul>
</cfsavecontent>

<p>The captured content is stored in a variable. Here it is displayed twice:</p>

<h4>First Display:</h4>
<cfoutput>#captured#</cfoutput>

<h4>Second Display:</h4>
<cfoutput>#captured#</cfoutput>

<h4>Length of captured content:</h4>
<cfoutput><p>#Len(captured)# characters</p></cfoutput>

<cfinclude template="../includes/footer.cfm">
