"""Exercise real local YAML parsing, worker comparison and downloads at a subpath."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, os, re, shutil, tempfile, threading
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def main():
    screenshots=ROOT/'browser-checks';screenshots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        shutil.copytree(ROOT/'dist',Path(temporary)/'composediff')
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=temporary))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"));page=browser.new_page(viewport={'width':1280,'height':1000});errors=[]
                page.on('pageerror',lambda e:errors.append(str(e)))
                for slug,count in [('docker-compose-change-example',6),('compose-environment-list-vs-map',0),('compose-volume-path-change',1)]:
                    page.goto(f'http://127.0.0.1:{server.server_port}/composediff/{slug}/')
                    expect(page.locator('#status')).to_contain_text(f'{count} structural change')
                    assert page.locator('#before').input_value()
                    assert page.locator('#worked-example').is_visible()
                    page.set_viewport_size({'width':360,'height':800})
                    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                    page.locator('.example-jumps a[href="#workspace"]').click()
                    assert page.url.endswith('/#workspace')
                    page.set_viewport_size({'width':1280,'height':1000})
                page.goto(f'http://127.0.0.1:{server.server_port}/composediff/')
                expect(page.locator('#compare')).to_be_enabled()
                page.locator('#before').fill('\n'.join(['# line'] * 100))
                expect(page.locator('.size').first).to_have_text('100 lines')
                page.locator('#before').evaluate('el => el.scrollTop = 10 * parseFloat(getComputedStyle(el).lineHeight)')
                expect(page.locator('.gutter pre').first).to_have_text(re.compile('^11\\s+12'))
                page.locator('#swap').click()
                expect(page.locator('.size').last).to_have_text('100 lines')
                page.locator('#clear').click()
                expect(page.locator('.size').last).to_have_text('1 line')
                page.locator('#example').select_option('0');page.locator('#load-example').click()
                expect(page.locator('#status')).to_contain_text('6 structural changes')
                expect(page.locator('#review-links')).to_contain_text('127.0.0.1:8080:80')
                page.locator('#service-list .service-row').first.click()
                assert page.locator('#filter-service').input_value()
                page.locator('#reset-filters').click()
                assert page.locator('#change-count').inner_text()==page.locator('#result-badge').inner_text()=='6'
                page.locator('.review-item').first.click()
                assert page.locator('.change-card').count()==1
                page.get_by_role('button',name='Show all changes').click()
                assert page.locator('.change-card').count()==6
                page.locator('#filter-category').select_option('ports');assert page.locator('.change-card').count()==1
                assert '[hidden]' in page.locator('#changes').inner_text()
                with page.expect_download() as event: page.locator('#save-json').click()
                data=json.loads(Path(event.value.path()).read_text());assert data['valuesIncluded'] is False;assert all(c['after'] in (None,'[hidden]') for c in data['changes'])
                page.locator('#reveal').check();expect(page.locator('#changes')).to_contain_text('127.0.0.1:8080:80')
                page.locator('#after').fill('services: {web: {image: PRIVATE_IMAGE}}')
                assert page.locator('#review').is_hidden()
                assert not page.locator('#reveal').is_checked()
                page.locator('#after').press('Control+Enter')
                expect(page.locator('#review')).to_be_visible()
                assert 'PRIVATE_IMAGE' not in page.locator('#results').inner_text()
                page.locator('#after').fill('services: [bad]');expect(page.locator('#save-json')).to_be_disabled();page.locator('#compare').click()
                expect(page.locator('#status')).to_contain_text('previous result is unchanged')
                page.locator('#example').select_option('1');page.locator('#load-example').click();expect(page.locator('#status')).to_contain_text('0 structural changes')
                expect(page.locator('#review')).to_contain_text('parsed settings match')
                page.locator('#tab-convert').click();page.locator('#command').fill('docker run -p 8080:80 --name local-web nginx:1.28');page.locator('#service-name').fill('frontend');page.locator('#convert').click()
                expect(page.locator('#convert-status')).to_contain_text('Draft created');expect(page.locator('#converted')).to_have_value(re.compile(r'frontend:'))
                with page.expect_download() as event:page.locator('#save-yaml').click()
                assert 'nginx:1.28' in Path(event.value.path()).read_text()
                page.locator('#command').fill('docker run --not-supported nginx');page.locator('#convert').click();expect(page.locator('#convert-status')).to_contain_text('Unsupported option');expect(page.locator('#save-yaml')).to_be_disabled()
                page.locator('#tab-compare').click();page.locator('#example').select_option('0');page.locator('#load-example').click();expect(page.locator('#status')).to_contain_text('6 structural changes')
                page.locator('#filter-category').select_option('');page.screenshot(path=str(screenshots/'desktop.png'),full_page=True)
                page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth');page.screenshot(path=str(screenshots/'mobile.png'),full_page=True)
                assert not errors,errors;browser.close()
            print('Browser checks passed: worker YAML comparison, redacted export, filters, stale result, converter and mobile layout')
        finally: server.shutdown()
if __name__=='__main__': main()
