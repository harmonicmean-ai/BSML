<cfscript>
x = 10;
y = 20;
total = x + y;
if (total GT 25) {
    status = "high";
} else {
    status = "low";
}
</cfscript>
<cfoutput>Total: #total#, Status: #status#</cfoutput>
