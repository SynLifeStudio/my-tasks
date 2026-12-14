"""Приёмка в изолированном профиле Chromium. Запускать при работающем HTTP-сервере."""
import shutil
import tempfile
from playwright.sync_api import sync_playwright, expect

URL = 'http://127.0.0.1:8765/'
errors = []


def start():
    global page, add, panel, field, titles
    context = pw.chromium.launch_persistent_context(
        profile, executable_path=shutil.which('chromium'), viewport={'width': 1280, 'height': 800})
    page = context.pages[0]
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(URL)
    page.set_default_timeout(4000)
    add = page.locator('#add summary')
    panel = page.locator('#tasks summary')
    field = page.locator('#add input')
    titles = page.locator('.toggle span')
    return context


def create(text):
    add.click()
    expect(field).to_be_focused()
    field.fill(text)
    field.press('Enter')
    expect(field).to_be_hidden()
    expect(page.get_by_role('status')).to_have_text('Задача добавлена')


def check(names, active):
    expect(titles).to_have_text(names)
    expect(page.locator('#count')).to_have_text(f'{active} / {len(names)}')
    expect(page.locator('[aria-pressed=true]')).to_have_count(len(names) - active)
    expect(page.locator('#clear')).to_have_count(1)
    assert page.locator('#clear').is_visible() == (active < len(names))


def reload(names, active):
    page.reload()
    expect(page.locator('details[open]')).to_have_count(0)
    panel.click()
    check(names, active)


def edit(index, value):
    page.locator('.edit').nth(index).click()
    editor = page.locator('li input')
    editor.fill(value)
    editor.press('Enter')


def size(width):
    page.set_viewport_size({'width': width, 'height': 740})
    page.wait_for_timeout(120)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')


def run():
    context = start()
    expect(page.locator('details[open]')).to_have_count(0)
    assert page.locator('footer img').evaluate('el => el.naturalWidth === 1254')
    size(320)
    page.keyboard.press('Tab')
    expect(add).to_be_focused()
    page.keyboard.press('Enter')
    expect(field).to_be_focused()
    size(320)
    field.press('Escape')
    panel.click()
    check([], 0)
    expect(page.locator('#empty')).to_be_visible()
    add.click()
    panel.click()
    expect(field).to_be_visible()
    for blank in ['', '   ']:
        field.fill(blank)
        field.press('Enter')
        expect(field).to_be_visible()
        check([], 0)
    field.fill('Черновик')
    page.get_by_text('Отмена').click()
    add.click()
    expect(field).to_have_value('')
    field.fill('А')
    page.get_by_text('Добавить', exact=True).click()
    expect(titles).to_be_hidden()
    reload(['А'], 1)
    create('Б')
    create('В')
    check(['А', 'Б', 'В'], 3)
    page.locator('.toggle svg').first.click()
    reload(['Б', 'В', 'А'], 2)
    titles.last.click()
    check(['А', 'Б', 'В'], 3)
    titles.nth(1).click()
    titles.first.click()
    check(['В', 'А', 'Б'], 1)
    edit(1, 'Новая')
    reload(['В', 'Новая', 'Б'], 1)
    edit(1, '   ')
    expect(page.locator('li input')).to_be_visible()
    page.locator('li [type=button]').click()
    check(['В', 'Новая', 'Б'], 1)
    page.locator('.remove').last.click()
    reload(['В', 'Новая'], 1)
    page.locator('#clear').click()
    reload(['В'], 1)
    page.goto('about:blank')
    page.go_back()
    expect(page.locator('#count')).to_have_text('1 / 1')
    context.close()
    context = start()
    panel.click()
    check(['В'], 1)
    page.locator('.remove').click()
    reload([], 0)
    print('1–19, 21 OK')
    create('Ш' * 16)
    size(1280)
    expect(titles).to_have_css('font-size', '16px')
    size(320)
    expect(titles).to_have_css('font-size', '14px')
    size(768)
    expect(titles).to_have_css('font-size', '16px')
    size(375)
    edit(0, 'i' * 16)
    expect(titles).to_have_css('font-size', '16px')
    long = 'Очень длинное название ' + 'Ж' * 180
    edit(0, long)
    for width in [320, 390, 768, 1366]:
        size(width)
        expect(titles).to_have_css('font-size', '14px')
        expect(titles).to_have_text(long)
        assert titles.evaluate('el => el.scrollWidth <= el.clientWidth && el.clientHeight > 22 && el.scrollHeight <= el.clientHeight')
        for control in ['.edit', '.remove']:
            box = page.locator(control).bounding_box()
            assert box['width'] == 44 and box['height'] >= 44
        assert page.locator('.toggle svg').bounding_box()['width'] == 24
        titles.click()
    edit(0, 'Дом')
    expect(titles).to_have_css('font-size', '16px')
    html = '<img src=x onerror="window.ran=1"><script>window.ran=1</script>'
    create(html)
    reload(['Дом', html], 2)
    assert not page.evaluate('window.ran || document.querySelector("li img, li script")')
    print('20, 22–24 OK')
    page.evaluate("() => { Storage.prototype.setItem = () => { throw Error('quota') } }")
    create('Нет места')
    expect(page.get_by_role('alert')).to_be_visible()
    check(['Дом', html, 'Нет места'], 3)
    page.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw Error()}})")
    page.reload()
    expect(page.get_by_role('alert')).to_be_visible()
    panel.click()
    create('Без хранения')
    check(['Без хранения'], 1)
    context.close()
    assert not errors, errors
    print('Отказ хранилища OK, ошибок JS нет')


with tempfile.TemporaryDirectory() as profile, sync_playwright() as pw:
    run()
