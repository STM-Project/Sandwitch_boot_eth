"""Run firmware HTTP decoding and page buffering with a simulated flash."""
import base64
import ctypes
import hashlib
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZipFile

with ZipFile('Sandwitch_boot_eth.zip') as archive:
    def source(name):
        return archive.read('STM32F103VET6_BOOT/' + name).decode('latin1').replace('\r\n', '\n')

    eth = source('Src/eth.c')
    http = source('Src/http.c')
    md5 = source('Src/md5.c').replace('#include "stm32f1xx_hal.h"', '')
    header = source('Inc/upload.h')
    web = source('Inc/http.h')

mock = """
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#define dbg3(x) ((void)0)
#define FLASH_PAGE_SIZE 2048
#define _JumpToProgr 0x0800A000
#define _AdrFlashToRAM 0x08077000
struct Zmienne_zapisywalne {
    struct { uint8_t eth[13], param; } s_Lan[1];
    struct { uint8_t val2[8]; } s_Kod[1];
    uint8_t pad[2048];
} Const;
uint8_t flash[_AdrFlashToRAM - _JumpToProgr];
int writes, fail, pending;
static int write_page(uint32_t addr, const uint8_t *page) {
    if (addr == _AdrFlashToRAM) {
        pending = page[13 ^ 3] & 2;
        return 1;
    }
    if (fail || !pending || addr != _JumpToProgr + writes * 2048 ||
        addr >= _AdrFlashToRAM) return 0;
    memcpy(flash + writes++ * 2048, page, 2048);
    return 1;
}
"""
code = mock + md5.replace('} MD5_CTX;', '} MD5_CTX;\nvoid MD5Update(MD5_CTX *, unsigned char *, unsigned int);')
code += http[http.index('static const char cd64'):http.index('/*\n\nstatic char encoding_table')]
code += eth[eth.index('static int save_upload_flag'):eth.index('void netstackTCPIPProcess(unsigned int len, tcpip_hdr* packet)   //tcpip')].replace('#include "upload.h"', header)
code += '\nint post(char *s){int ok=upload_request(s); if(!ok) next_chunk=0; return ok;}'
with tempfile.TemporaryDirectory() as tmp:
    so = Path(tmp) / 'test.so'
    subprocess.run(['cc','-shared','-fPIC','-O2','-x','c','-','-o',so],input=code.encode(),check=True)
    lib = ctypes.CDLL(str(so))

def var(name):
    return ctypes.c_int.in_dll(lib, name)

def packets(data):
    for i in range(0,len(data),510):
        part = base64.b64encode(data[i:i+510])
        tag = 'Start_' if not i else 'End_' if i+510 >= len(data) else ''
        url = f'POST /uploader.php_{tag}{1+i//510}_*{len(part)}_{hashlib.md5(part).hexdigest()}'
        yield url.encode()+b' HTTP/1.0\r\n\r\n--abc\r\nContent-Disposition: form-data; name="file"\r\n\r\n'+part+b'\r\n--abc--'

for n in [1,2,3,502,2047,2048,2049,204800,218*2048]:
    data = bytes(range(256))*(n//256)+bytes(range(n%256))
    var('writes').value=0
    before=0
    for i,req in enumerate(packets(bytes(2048)+data)):
        assert lib.post(req), (n,i)
        before += (min((i+1)*510,2048+n)-1)//2048 - max(1,i*510//2048)+1 if (i+1)*510>2048 else 0
    pages = (n+2047)//2048
    assert var('writes').value==pages and not var('pending').value
    assert bytes((ctypes.c_ubyte*(pages*2048)).in_dll(lib,'flash'))==data.ljust(pages*2048,b'\xff')
    print(n, 'bytes: page erases',before,'->',pages)

reqs=list(packets(bytes(4096)))
assert not lib.post(reqs[-1])
assert not lib.post(reqs[0].replace(b'AAAA',b'BAAA',1))
assert lib.post(reqs[0]) and not lib.post(reqs[2])
assert not all(map(lib.post, packets(bytes([1])*4096)))
var('writes').value=0
var('fail').value=1
assert all(map(lib.post,reqs[:-1])) and not lib.post(reqs[-1]) and var('pending').value
print('Invalid digest, sequence, header and write failure rejected')

# Exercise the exact browser code with asynchronous responses and a fake file.
script=web[web.index('function openFile(event)'):web.index('</script>',web.index('function openFile(event)'))]
script=script.replace(r'\r\n'+chr(92),'')
subprocess.run(['node'],check=True,input=(script+"""
const assert=require('node:assert/strict');
const md5=s=>require('crypto').createHash('md5').update(s).digest('hex');
const elements={ser:{},demo:{}};
const document={getElementById:id=>elements[id]};
let progress;
function update_progress(x){progress=x;}
class FileReader {readAsBinaryString(file){this.result=file.data;this.onload();}}
let queue=[];
class XMLHttpRequest {
 open(method,url){assert.equal(method,'POST');this.url=url;}
 send(data){this.part=data.get('file');queue.push(this);}
}
for(const size of [2550,2551,2549,448512]){
 const data='x'.repeat(size), input={files:[{size,data}]};
 openFile({target:input});
 let result='', nr=1;
 while(queue.length){
  assert.equal(queue.length,1);
  const x=queue.shift();
  result+=atob(x.part);
  const tag=nr===1?'Start_':result.length===size?'End_':'';
  assert.equal(x.url,'uploader.php_'+tag+nr+'_*'+x.part.length+'_'+md5(x.part));
  x.status=200;x.responseText='Dziekuje';x.onload();nr++;
 }
 assert.equal(result,data);
 assert.equal(progress,100);
 assert.equal(input.disabled,false);
}
openFile({target:{files:[{size:2550,data:'x'.repeat(2550)}]}});
const failed=queue.shift();failed.status=400;failed.onload();
assert.equal(queue.length,0);
assert.equal(progress,0);
console.log('Browser chunk boundaries, acknowledgements and HTTP errors OK');
""").encode())

# Optional integration test: python3 tests/upload.py --browser after make verify
import sys
if '--browser' in sys.argv:
    import re
    import shutil
    from playwright.sync_api import sync_playwright
    from urllib.parse import urlsplit

    tools = shutil.which('arm-none-eabi-nm') or '/workspace/stm32/sdk/usr/bin/arm-none-eabi-nm'
    symbols = subprocess.check_output([tools, '-S', 'build/source.elf'], text=True)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'flash.bin'
        subprocess.run([tools[:-2]+'objcopy', '-I', 'ihex', '-O', 'binary',
                        'Sandwitch_boot_eth.hex', path], check=True)
        image = path.read_bytes()

    def fragment(i):
        match = re.search(r'(\w+) (\w+) r HttpUpload_'+str(i), symbols)
        offset = int(match[1],16) - 0x08000000
        return image[offset:offset+int(match[2],16)-1]

    html = b''.join(fragment(i) for i in (1,2,3))
    var('writes').value = var('fail').value = 0
    results, errors = [], []
    def route(r):
        req = r.request
        if req.method == 'GET':
            return r.fulfill(body=html,content_type='text/html')
        msg = 'POST '+urlsplit(req.url).path+' HTTP/1.1\r\n'
        msg += ''.join(k+': '+v+'\r\n' for k,v in req.headers.items())
        ok = lib.post((msg+'\r\n').encode()+req.post_data_buffer)
        results.append(ok)
        r.fulfill(status=200 if ok else 400,body='Dziekuje' if ok else 'Blad')

    data = bytes(range(256))*80
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
        page = browser.new_page()
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.route('**/*',route)
        page.goto('http://device.test/')
        assert page.evaluate('typeof openFile')=='function', errors
        page.set_input_files('input',dict(name='test.bin',mimeType='application/octet-stream',
                                          buffer=bytes(2048)+data))
        page.wait_for_function("document.getElementById('demo').textContent==='100'",timeout=10000)
        assert not errors and all(results) and len(results)==45
        assert bytes((ctypes.c_ubyte*len(data)).in_dll(lib,'flash'))==data
        print(len(results),'POSTs,',page.locator('#demo').inner_text(),page.locator('#ser').inner_text())
        browser.close()
