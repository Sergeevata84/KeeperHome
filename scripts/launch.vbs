Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

Root = fso.GetParentFolderName(fso.GetParentFolderName(WScript.ScriptFullName))
WshShell.CurrentDirectory = Root

ready = False

On Error Resume Next
Set http = CreateObject("MSXML2.XMLHTTP")
http.Open "GET", "http://127.0.0.1:8000/api/health", False
http.Send
If Err.Number = 0 Then
    If http.Status = 200 Then ready = True
End If
Err.Clear
On Error GoTo 0

If Not ready Then
    WshShell.Run "cmd /c cd /d """ & Root & """ && pythonw.exe -m uvicorn web.app:app --host 127.0.0.1 --port 8000 --log-level error", 0, False

    For i = 1 To 20
        WScript.Sleep 1000
        On Error Resume Next
        Err.Clear
        Set http = CreateObject("MSXML2.XMLHTTP")
        http.Open "GET", "http://127.0.0.1:8000/api/health", False
        http.Send
        If Err.Number = 0 Then
            If http.Status = 200 Then ready = True : Exit For
        End If
        Err.Clear
        On Error GoTo 0
    Next
End If

If ready Then
    WshShell.Run "cmd /c start """" msedge.exe --app=http://127.0.0.1:8000/ --no-first-run 2>nul || start """" chrome.exe --app=http://127.0.0.1:8000/ --no-first-run 2>nul || start http://127.0.0.1:8000/", 0, False
End If
