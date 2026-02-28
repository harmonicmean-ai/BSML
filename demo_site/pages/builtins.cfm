<cfinclude template="../includes/header.cfm">

<h2>Built-in Functions Demo</h2>

<cfoutput>
<!--- String functions --->
<h3>String Functions</h3>
<cfset str = "Hello, World!">
<p>Original: "#str#"</p>
<p>Len: #Len(str)#</p>
<p>UCase: #UCase(str)#</p>
<p>LCase: #LCase(str)#</p>
<p>Left(str, 5): #Left(str, 5)#</p>
<p>Right(str, 6): #Right(str, 6)#</p>
<p>Mid(str, 8, 5): #Mid(str, 8, 5)#</p>
<p>Reverse: #Reverse(str)#</p>
<p>Trim("  spaces  "): "#Trim("  spaces  ")#"</p>
<p>Replace(str, "World", "BSML"): #Replace(str, "World", "BSML")#</p>
<p>Find("World", str): #Find("World", str)#</p>

<!--- Numeric functions --->
<h3>Numeric Functions</h3>
<p>Abs(-42): #Abs(-42)#</p>
<p>Ceiling(3.2): #Ceiling(3.2)#</p>
<p>Floor(3.8): #Floor(3.8)#</p>
<p>Round(3.567, 2): #Round(3.567)#</p>
<p>Max(10, 20): #Max(10, 20)#</p>
<p>Min(10, 20): #Min(10, 20)#</p>
<p>NumberFormat(1234567.89, "9,999,999.99"): #NumberFormat(1234567.89, "9,999,999.99")#</p>

<!--- Date functions --->
<h3>Date/Time Functions</h3>
<cfset now_dt = Now()>
<p>Now(): #now_dt#</p>
<p>Year: #Year(now_dt)#</p>
<p>Month: #Month(now_dt)#</p>
<p>Day: #Day(now_dt)#</p>
<p>Hour: #Hour(now_dt)#</p>
<p>Minute: #Minute(now_dt)#</p>
<p>DayOfWeek: #DayOfWeek(now_dt)#</p>
<p>DayOfWeekAsString: #DayOfWeekAsString(DayOfWeek(now_dt))#</p>
<p>DateFormat(now, "mm/dd/yyyy"): #DateFormat(now_dt, "mm/dd/yyyy")#</p>
<p>TimeFormat(now, "hh:nn tt"): #TimeFormat(now_dt, "hh:nn tt")#</p>

<!--- List functions --->
<h3>List Functions</h3>
<cfset myList = "apple,banana,cherry,date,elderberry">
<p>List: "#myList#"</p>
<p>ListLen: #ListLen(myList)#</p>
<p>ListFirst: #ListFirst(myList)#</p>
<p>ListLast: #ListLast(myList)#</p>
<p>ListGetAt(3): #ListGetAt(myList, 3)#</p>
<p>ListFind("cherry"): #ListFind(myList, "cherry")#</p>
<p>ListSort(text, asc): #ListSort(myList, "text", "asc")#</p>

<!--- Array functions --->
<h3>Array Functions</h3>
<cfset arr = ArrayNew(1)>
<cfset ArrayAppend(arr, "first")>
<cfset ArrayAppend(arr, "second")>
<cfset ArrayAppend(arr, "third")>
<p>ArrayLen: #ArrayLen(arr)#</p>
<p>Array[1]: #arr[1]#</p>
<p>Array[2]: #arr[2]#</p>
<p>Array[3]: #arr[3]#</p>

<!--- Struct functions --->
<h3>Struct Functions</h3>
<cfset s = StructNew()>
<cfset StructInsert(s, "name", "BSML")>
<cfset StructInsert(s, "version", "0.1.0")>
<cfset StructInsert(s, "type", "transpiler")>
<p>StructCount: #StructCount(s)#</p>
<p>StructKeyList: #StructKeyList(s)#</p>
<p>StructKeyExists("name"): #StructKeyExists(s, "name")#</p>
<p>StructFind("version"): #StructFind(s, "version")#</p>

<!--- Decision functions --->
<h3>Decision Functions</h3>
<p>IsNumeric("42"): #IsNumeric("42")#</p>
<p>IsNumeric("abc"): #IsNumeric("abc")#</p>
<p>IsDate("2024-01-15"): #IsDate("2024-01-15")#</p>
<p>IsBoolean("yes"): #IsBoolean("yes")#</p>
<p>IsArray(arr): #IsArray(arr)#</p>
<p>IsStruct(s): #IsStruct(s)#</p>

<!--- Misc functions --->
<h3>Misc Functions</h3>
<p>CreateUUID(): #CreateUUID()#</p>
<p>Hash("hello"): #Hash("hello")#</p>
<p>YesNoFormat(true): #YesNoFormat(true)#</p>
<p>YesNoFormat(false): #YesNoFormat(false)#</p>
</cfoutput>

<cfinclude template="../includes/footer.cfm">
