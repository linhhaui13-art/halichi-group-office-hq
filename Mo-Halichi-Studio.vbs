Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
hqDir = fso.GetParentFolderName(WScript.ScriptFullName)
sh.CurrentDirectory = hqDir
pyScript = hqDir & "\backend\launch_halichi_app.py"
pyw = ""
localApp = sh.ExpandEnvironmentStrings("%LOCALAPPDATA%")
cands = Array( _
  localApp & "\Programs\Python\Python311\pythonw.exe", _
  localApp & "\Programs\Python\Python312\pythonw.exe", _
  localApp & "\Programs\Python\Python313\pythonw.exe" _
)
For Each c In cands
  If fso.FileExists(c) Then
    pyw = c
    Exit For
  End If
Next
If pyw = "" Then pyw = "pythonw.exe"
sh.Run """" & pyw & """ """ & pyScript & """", 0, False
