<cfinclude template="../includes/header.cfm">

<h2>Silent Demo</h2>

<p>Text before cfsilent block.</p>

<cfsilent>
<!--- This content is suppressed --->
<cfset hiddenVar = "I was set inside cfsilent">
<cfset hiddenCalc = 100 * 50>
This text should NOT appear in the output.
</cfsilent>

<p>Text after cfsilent block.</p>

<cfoutput>
<p>But variables set inside cfsilent are available: #hiddenVar#</p>
<p>Calculated value: #hiddenCalc#</p>
</cfoutput>

<cfinclude template="../includes/footer.cfm">
