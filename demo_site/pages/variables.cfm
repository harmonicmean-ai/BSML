<cfinclude template="../includes/header.cfm">

<h2>Variables Demo</h2>

<!--- cfset --->
<h3>cfset</h3>
<cfset greeting = "Hello World">
<cfset count = 42>
<cfset pi_val = 3.14159>
<cfset isActive = true>

<cfoutput>
<p>greeting: #greeting#</p>
<p>count: #count#</p>
<p>pi_val: #pi_val#</p>
<p>isActive: #isActive#</p>
</cfoutput>

<!--- cfparam --->
<h3>cfparam</h3>
<cfparam name="color" default="blue">
<cfparam name="size" default="10">
<cfoutput>
<p>color (default): #color#</p>
<p>size (default): #size#</p>
</cfoutput>

<!--- Scope access --->
<h3>Scope Access</h3>
<cfset variables.localVar = "I am in VARIABLES scope">
<cfoutput>
<p>variables.localVar: #variables.localVar#</p>
</cfoutput>

<!--- String concatenation --->
<h3>String Concatenation</h3>
<cfset firstName = "John">
<cfset lastName = "Doe">
<cfset fullName = firstName & " " & lastName>
<cfoutput>
<p>Full name: #fullName#</p>
</cfoutput>

<!--- Arithmetic --->
<h3>Arithmetic</h3>
<cfset a = 10>
<cfset b = 3>
<cfoutput>
<p>#a# + #b# = #a + b#</p>
<p>#a# - #b# = #a - b#</p>
<p>#a# * #b# = #a * b#</p>
<p>#a# MOD #b# = #a MOD b#</p>
</cfoutput>

<cfinclude template="../includes/footer.cfm">
