<cfinclude template="../includes/header.cfm">

<h2>File Operations Demo</h2>

<!--- Write a file --->\
<h3>Write a File</h3>
<cfset testDir = ExpandPath("../data/")>
<cfset testFile = testDir & "test_output.txt">

<cftry>
<cffile action="write" file="#testFile#" output="Hello from BSML! Written at: #Now()#">
<cfoutput><p>Wrote file: #testFile#</p></cfoutput>

<!--- Read it back --->
<h3>Read the File</h3>
<cffile action="read" file="#testFile#" variable="fileContent">
<cfoutput><p>File contents: #fileContent#</p></cfoutput>

<!--- Append to it --->
<h3>Append to File</h3>
<cffile action="append" file="#testFile#" output=" -- Appended text!">
<cffile action="read" file="#testFile#" variable="updatedContent">
<cfoutput><p>After append: #updatedContent#</p></cfoutput>

<!--- List directory --->
<h3>Directory Listing</h3>
<cfdirectory action="list" directory="#testDir#" name="dirList">
<cfoutput query="dirList">
<p>#name# - #type# - #size# bytes</p>
</cfoutput>

<cfcatch type="any">
<cfoutput>
<p>File operation error: #cfcatch.MESSAGE#</p>
<p>(File operations require proper sandboxing configuration.)</p>
</cfoutput>
</cfcatch>
</cftry>

<cfinclude template="../includes/footer.cfm">
