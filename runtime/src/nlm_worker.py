import json, logging, os, re, shutil, subprocess, time
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

BASE = Path(os.getenv('TOPICBRIEF_BRIDGE_DIR', '/var/lib/dcnlm-bridge'))
HOME = Path(os.getenv('TOPICBRIEF_BROWSER_HOME', '/var/lib/dcnlm'))
PROFILE = HOME / 'profile'
log = logging.getLogger('dcnlm')

def dismiss_tutorial(page):
    dialog = page.get_by_role('dialog', name='Welcome to Notebook LM - Tutorial')
    try:
        dialog.wait_for(state='visible', timeout=5000)
    except Exception:
        return
    dialog.get_by_role('button', name='Okay', exact=True).click(timeout=10000)
    dialog.wait_for(state='hidden', timeout=10000)

def save(path, data):
    tmp = path.with_name(path.name + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False))
    os.chmod(tmp, 0o660)
    os.replace(tmp, path)

def generate(job, folder):
    url = job.get('url', '')
    pdf = job.get('pdf', '')
    if pdf and not re.fullmatch(r'pdf-[a-f0-9]{32}\.pdf', pdf):
        raise ValueError('Invalid PDF name')
    if not pdf and urlsplit(url).scheme != 'https':
        raise ValueError('HTTPS required')
    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(str(PROFILE), headless=True,
            accept_downloads=True, timeout=60000, chromium_sandbox=False)
        try:
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.set_default_timeout(25000)
            marker = folder / 'notebook.txt'
            if marker.exists():
                page.goto(marker.read_text().strip(), wait_until='domcontentloaded')
            else:
                page.goto('https://notebook.google.com/', wait_until='domcontentloaded')
                if 'accounts.google.com' in page.url:
                    raise RuntimeError('Google login required')
                page.get_by_role('button', name=re.compile('^(Create notebook|New notebook)$')).click(timeout=60000)
                page.wait_for_url(re.compile(r'/notebook/[0-9a-f-]{36}(?:[?#].*)?$'), timeout=90000)
                marker.write_text(page.url)
            if not (folder / 'source-added').exists() and not (folder / 'requested').exists():
                if pdf:
                    upload = page.get_by_role('button', name='Upload files', exact=True)
                    if not upload.is_visible():
                        page.get_by_role('button', name='Add source', exact=True).click(timeout=60000)
                    with page.expect_file_chooser(timeout=60000) as chooser:
                        upload.click(timeout=60000)
                    chooser.value.set_files(str(BASE / 'in' / pdf))
                    log.info('PDF uploaded')
                else:
                    websites = page.get_by_role('button', name='Websites', exact=True)
                    page.get_by_role('button', name=re.compile('^(Websites|Add source|Add a source)$')).first.wait_for(timeout=60000)
                    if not websites.is_visible():
                        page.get_by_role('button', name='Add source', exact=True).click(timeout=60000)
                    log.info('Opening website source')
                    page.get_by_role('button', name='Websites', exact=True).click(timeout=90000)
                    page.get_by_role('textbox', name='Enter URLs').fill(url)
                    page.get_by_role('button', name='Insert', exact=True).click()
                    log.info('Website source submitted')
                    page.get_by_role('textbox', name='Enter URLs').wait_for(state='hidden', timeout=90000)
                dismiss_tutorial(page)
                page.get_by_role('button', name='Audio Overview', exact=True).wait_for(timeout=180000)
                (folder / 'source-added').write_text('1')
                log.info('Website source ready')
            # Resume after a generation request without creating another one.
            requested = folder / 'requested'
            if not requested.exists():
                dismiss_tutorial(page)
                page.get_by_role('button', name='Audio Overview', exact=True).click()
                log.info('Audio Overview opened')
                fmt = job.get('format', 'Deep Dive')
                if fmt not in ('Deep Dive', 'Brief', 'Immersive'):
                    raise ValueError('Invalid format')
                try:
                    page.get_by_text(fmt, exact=True).click(timeout=10000)
                except Exception:
                    log.warning('Audio format unavailable: requested=%s dialogs=%s visible_formats=%s',
                                fmt, page.get_by_role('dialog').count(),
                                [v for v in ('Deep Dive', 'Brief', 'Immersive') if page.get_by_text(v, exact=True).first.is_visible()])
                    raise
                log.info('Audio format selected')
                lang = 'فارسی' if job.get('language', 'fa') == 'fa' else 'English'
                control = page.get_by_text('Choose language', exact=True).locator('..').get_by_role('button').first
                label = re.compile(r'(?:^|\s)' + re.escape(lang) + r'$')
                if not label.search(control.inner_text().strip()):
                    control.click()
                    log.info('Language menu opened')
                    option = page.get_by_role('option', name=lang, exact=True).or_(page.get_by_role('menuitem', name=lang, exact=True)).filter(visible=True)
                    text_option = page.get_by_text(lang, exact=True).filter(visible=True)
                    option.or_(text_option).first.wait_for(timeout=10000)
                    if option.count() == 1:
                        option.click(timeout=10000)
                    else:
                        text_option.click(timeout=10000)
                    control.filter(has_text=label).wait_for(timeout=10000)
                log.info('Audio language selected: %s', lang)
                focus = job.get('focus', '')
                if focus:
                    page.get_by_role('textbox', name=re.compile('What should the AI hosts focus')).fill(focus)
                page.get_by_role('button', name='Generate now', exact=True).click()
                requested.write_text('1')
                log.info('Audio generation requested')
            deadline = time.monotonic() + 1200
            while time.monotonic() < deadline:
                # Only inspect audio item menus in Studio. Never generate a second artifact here.
                menus = page.get_by_role('button', name='More', exact=True)
                for i in range(menus.count()):
                    try:
                        menus.nth(i).click(timeout=2500)
                        dl = page.get_by_text('Download', exact=True)
                        if dl.is_visible():
                            with page.expect_download(timeout=30000) as pending:
                                dl.click()
                            download = pending.value
                            target = folder / ('audio' + (Path(download.suggested_filename).suffix or '.m4a'))
                            download.save_as(str(target))
                            return target
                        page.keyboard.press('Escape')
                    except Exception:
                        page.keyboard.press('Escape')
                page.wait_for_timeout(15000)
            raise TimeoutError('Audio not ready')
        finally:
            ctx.close()

def main():
    logging.basicConfig(level=logging.INFO)
    while True:
        if not (HOME / 'login-ready').exists():
            time.sleep(30)
            continue
        for path in (BASE / 'in').glob('*.json'):
            if not re.fullmatch(r'[a-zA-Z0-9_-]{1,100}', path.stem):
                continue
            result = BASE / 'out' / (path.stem + '.json')
            if result.exists():
                continue
            folder = HOME / 'jobs' / path.stem
            folder.mkdir(parents=True, exist_ok=True)
            try:
                job = json.loads(path.read_text())
                audio = next((x for x in folder.glob('audio.*') if x.stat().st_size), None)
                if audio is None:
                    audio = generate(job, folder)
                if audio.stat().st_size > 48 * 1024 * 1024:
                    compressed = folder / 'compressed.m4a'
                    subprocess.run(['ffmpeg','-nostdin','-y','-i',str(audio),'-vn','-ac','1','-b:a','64k',str(compressed)],
                                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    audio = compressed
                if audio.stat().st_size > 48 * 1024 * 1024:
                    raise ValueError('Audio exceeds Telegram limit')
                dest = BASE / 'out' / (path.stem + '.audio')
                shutil.copyfile(audio, dest.with_suffix('.partial'))
                os.chmod(dest.with_suffix('.partial'), 0o660)
                os.replace(dest.with_suffix('.partial'), dest)
                save(result, {'extension': audio.suffix})
                log.info('Ready %s', path.stem)
            except Exception as exc:
                log.warning('Job %s failed: %s', path.stem, type(exc).__name__)
                time.sleep(60)
        time.sleep(10)

if __name__ == '__main__':
    main()
