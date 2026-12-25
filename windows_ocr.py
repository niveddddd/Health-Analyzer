from pathlib import Path
import subprocess,base64,tempfile
from PIL import Image,ImageDraw,ImageFont
import io

_SCRIPT = r"""
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime] | Out-Null
[Windows.Storage.Streams.IRandomAccessStreamWithContentType,Windows.Storage.Streams,ContentType=WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.SoftwareBitmap,Windows.Graphics.Imaging,ContentType=WindowsRuntime] | Out-Null
[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime] | Out-Null
[Windows.Media.Ocr.OcrResult,Windows.Foundation,ContentType=WindowsRuntime] | Out-Null
$method=[System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {$_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'} | Select-Object -First 1
function Wait-WindowsOperation($operation,[Type]$resultType) {
 $task=$method.MakeGenericMethod($resultType).Invoke($null,@($operation))
 $task.GetAwaiter().GetResult()
}
$engine=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if (!$engine) {throw 'Windows OCR unavailable'}
$file=Wait-WindowsOperation ([Windows.Storage.StorageFile]::GetFileFromPathAsync($env:LOCAL_SCAN_PATH)) ([Windows.Storage.StorageFile])
$stream=Wait-WindowsOperation ($file.OpenReadAsync()) ([Windows.Storage.Streams.IRandomAccessStreamWithContentType])
try {
 $decoder=Wait-WindowsOperation ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
 $bitmap=Wait-WindowsOperation ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
 $result=Wait-WindowsOperation ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
 [Console]::OutputEncoding=[Text.Encoding]::UTF8
 [Console]::Write($result.Text)
} finally {$stream.Dispose()}
"""
def read_image(upload):
    import os
    with Image.open(upload) as image, tempfile.TemporaryDirectory() as tmp:
        image.thumbnail((3000,3000))
        path=Path(tmp)/'scan.png'
        image.convert('RGB').save(path)
        result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',_SCRIPT],env=dict(os.environ,LOCAL_SCAN_PATH=str(path)),capture_output=True,timeout=35,creationflags=subprocess.CREATE_NO_WINDOW)
        if result.returncode:
            raise RuntimeError('Windows text recognition failed. Check the installed OCR language.')
        return result.stdout.decode('utf-8-sig').strip()
if __name__=='__main__':
    image=Image.new('RGB',(850,150),'white')
    ImageDraw.Draw(image).text((40,30),'Sample text 12345',font=ImageFont.truetype('arial.ttf',60),fill='black')
    buf=io.BytesIO()
    image.save(buf,format='PNG')
    text=read_image(buf)
    print(text)
    assert '12345' in text
