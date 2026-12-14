'use strict';

const key = 'synlife.my-tasks.v1';
const add = document.querySelector('#add');
const panel = document.querySelector('#tasks');
const list = document.querySelector('ul');
const clearButton = document.querySelector('#clear');
const message = document.querySelector('[role=status]');
const entry = add.querySelector('form');
const input = entry.querySelector('input');
let timer;
let writable = true;

function warn() {
  document.querySelector('#warning').textContent =
    'Не удалось сохранить данные в браузере. Изменения могут быть потеряны после закрытия или обновления страницы.';
}

function load() {
  try {
    const data = JSON.parse(localStorage.getItem(key) ?? '[]');
    if (!Array.isArray(data) || !data.every(task =>
      task && typeof task.id === 'string' && typeof task.title === 'string' &&
      task.title.trim() && typeof task.done === 'boolean' &&
      Number.isSafeInteger(task.order)) ||
      new Set(data.map(task => task.id)).size !== data.length) {
      throw new Error('Некорректный список');
    }
    return data;
  } catch {
    writable = false; // Не перезаписываем данные, которые не удалось прочитать.
    warn();
    return [];
  }
}

let tasks = load();
let nextOrder = tasks.reduce((n, task) => Math.max(n, task.order + 1), 0);

function update() {
  if (writable) {
    try {
      localStorage.setItem(key, JSON.stringify(tasks));
      document.querySelector("#warning").textContent = "";
    } catch {
      warn();
    }
  }
  render();
}

// Измеряем одну строку в том же шрифте и контейнере, где будет показан текст.
function fit(label) {
  if (!label.clientWidth) return;
  label.style.whiteSpace = 'pre';
  for (const size of [16, 15, 14]) {
    label.style.fontSize = size + 'px';
    if (label.scrollWidth <= label.clientWidth) break;
  }
  label.style.whiteSpace = '';
}

const resize = new ResizeObserver(entries => {
  for (const {target} of entries) fit(target);
});

function edit(row, task) {
  const form = entry.cloneNode(true);
  const field = form.querySelector('input');
  field.value = task.title;
  field.setAttribute('aria-label', 'Название задачи');
  form.querySelector('button').textContent = 'Сохранить';
  const controls = [...row.children];
  row.replaceChildren(form);
  field.focus();
  field.select();

  function close() {
    row.replaceChildren(...controls);
    row.querySelector('.edit').focus();
  }
  form.onsubmit = event => {
    event.preventDefault();
    if (!field.value.trim()) return;
    task.title = field.value.trim();
    close();
    update();
  };
  form.querySelector('[type=button]').onclick = close;
  field.onkeydown = event => {
    if (event.key === 'Escape') close();
  };
}

function createRow(task) {
  const row = document.querySelector('template').content.firstElementChild.cloneNode(true);
  resize.observe(row.querySelector('span'));
  row.querySelector('.toggle').onclick = event => {
    const button = event.currentTarget;
    task.done = !task.done;
    update();
    button.focus();
  };
  row.querySelector('.edit').onclick = () => edit(row, task);
  row.querySelector('.remove').onclick = () => {
    const neighbor = row.nextElementSibling || row.previousElementSibling;
    tasks = tasks.filter(item => item !== task);
    update();
    (neighbor?.querySelector('button') || panel.querySelector('summary')).focus();
  };
  return row;
}

const rows = new Map();
function render() {
  tasks.sort((a, b) => a.done - b.done || a.order - b.order);
  const active = tasks.filter(task => !task.done).length;
  document.querySelector('#count').textContent = active + ' / ' + tasks.length;
  document.querySelector('#empty').hidden = tasks.length > 0;
  clearButton.hidden = active === tasks.length;

  for (const [task, row] of rows) {
    if (!tasks.includes(task)) {
      const label = row.querySelector('span');
      if (label) resize.unobserve(label);
      row.remove();
      rows.delete(task);
    }
  }
  tasks.forEach((task, index) => {
    if (!rows.has(task)) rows.set(task, createRow(task));
    const row = rows.get(task);
    if (row !== list.children[index]) list.insertBefore(row, list.children[index] || null);
    const toggle = row.querySelector('.toggle');
    if (!toggle) return; // Сохраняем незавершённое редактирование другой строки.
    toggle.setAttribute('aria-pressed', task.done);
    const label = toggle.querySelector('span');
    if (label.textContent !== task.title) {
      label.textContent = task.title;
      fit(label);
    }
  });
}

function cancel() {
  entry.reset();
  add.open = false;
  add.querySelector('summary').focus();
}

add.ontoggle = () => {
  if (add.open) input.focus();
};
entry.querySelector('[type=button]').onclick = cancel;
input.onkeydown = event => {
  if (event.key === 'Escape') cancel();
};
entry.onsubmit = event => {
  event.preventDefault();
  const title = input.value.trim();
  if (!title) return;
  const order = nextOrder++;
  const id = crypto.randomUUID?.() ?? Date.now() + '-' + order;
  tasks.push({id, title, done: false, order});
  update();
  cancel();
  message.textContent = 'Задача добавлена';
  clearTimeout(timer);
  timer = setTimeout(() => { message.textContent = ''; }, 2000);
};
clearButton.onclick = () => {
  tasks = tasks.filter(task => !task.done);
  update();
  panel.querySelector('summary').focus();
};

render();
