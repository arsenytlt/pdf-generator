const modeInputs = document.querySelectorAll('input[name="source_mode"]');
const panels = document.querySelectorAll('[data-panel]');
const submitButton = document.querySelector('[data-submit-button]');
const fileInput = document.querySelector('[data-file-input]');
const fileName = document.querySelector('[data-file-name]');
const dropZone = document.querySelector('[data-drop-zone]');
const form = document.querySelector('[data-generator-form]');

function updateMode() {
  const active = document.querySelector('input[name="source_mode"]:checked')?.value || 'sample';
  panels.forEach((panel) => panel.classList.toggle('is-hidden', panel.dataset.panel !== active));
  if (submitButton) {
    submitButton.disabled = active === 'upload' ? false : !document.querySelector('#sample_name option');
  }
}

function showFile(file) {
  if (!fileName) return;
  fileName.textContent = file ? file.name : 'Файл не выбран';
}

modeInputs.forEach((input) => input.addEventListener('change', updateMode));
fileInput?.addEventListener('change', () => showFile(fileInput.files?.[0]));

['dragenter', 'dragover'].forEach((eventName) => {
  dropZone?.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropZone.classList.add('is-dragging');
  });
});

['dragleave', 'drop'].forEach((eventName) => {
  dropZone?.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropZone.classList.remove('is-dragging');
  });
});

dropZone?.addEventListener('drop', (event) => {
  const file = event.dataTransfer?.files?.[0];
  if (file && fileInput) {
    const transfer = new DataTransfer();
    transfer.items.add(file);
    fileInput.files = transfer.files;
    showFile(file);
  }
});

form?.addEventListener('submit', () => {
  if (!submitButton) return;
  submitButton.disabled = true;
  submitButton.querySelector('span')?.replaceChildren('Создаём PDF…');
});

updateMode();

if (document.querySelector('#result')) {
  document.querySelector('#result').scrollIntoView({ behavior: 'smooth', block: 'start' });
}
