<cfinclude template="../includes/header.cfm">

<h2>CFScript Demo</h2>

<cfscript>
// Assignment
message = "Hello from cfscript!";
WriteOutput("<h3>Assignment</h3>");
WriteOutput("<p>" & message & "</p>");

// If/else
temperature = 72;
WriteOutput("<h3>If/Else</h3>");
if (temperature GT 80) {
    WriteOutput("<p>It's hot!</p>");
} else if (temperature GT 60) {
    WriteOutput("<p>It's nice out.</p>");
} else {
    WriteOutput("<p>It's cold.</p>");
}

// For loop
WriteOutput("<h3>For Loop</h3>");
total = 0;
for (i = 1; i LTE 5; i = i + 1) {
    total = total + i;
    WriteOutput("<p>i=" & i & ", running total=" & total & "</p>");
}

// While loop
WriteOutput("<h3>While Loop</h3>");
n = 10;
while (n GT 0) {
    WriteOutput("<p>Countdown: " & n & "</p>");
    n = n - 2;
}

// Do-while loop
WriteOutput("<h3>Do-While Loop</h3>");
x = 1;
do {
    WriteOutput("<p>x = " & x & "</p>");
    x = x * 2;
} while (x LTE 16);

// Switch
WriteOutput("<h3>Switch</h3>");
status = "active";
switch (status) {
    case "active":
        WriteOutput("<p>Status is active</p>");
        break;
    case "inactive":
        WriteOutput("<p>Status is inactive</p>");
        break;
    default:
        WriteOutput("<p>Unknown status</p>");
}
</cfscript>

<cfinclude template="../includes/footer.cfm">
