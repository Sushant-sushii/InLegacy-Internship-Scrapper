const themeToggle = document.getElementById('themeToggle');
const searchInput = document.getElementById('searchInput');
const resultsCount = document.getElementById('resultsCount');

function setTheme(mode) {
  document.body.classList.toggle('light', mode === 'light');
  themeToggle.textContent = mode === 'dark' ? 'Light Mode' : 'Dark Mode';
  localStorage.setItem('inlegacyTheme', mode);
}

function initTheme() {
  const saved = localStorage.getItem('inlegacyTheme');
  const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
  setTheme(saved || (prefersDark ? 'dark' : 'light'));
}

function updateResults() {
  const query = searchInput.value.trim().toLowerCase();
  const cards = document.querySelectorAll('.listing-card');
  let visible = 0;

  cards.forEach(card => {
    const title = card.dataset.title;
    const company = card.dataset.company;
    const role = card.dataset.role;
    const type = card.dataset.type;
    const mode = card.dataset.mode;
    const deadline = card.dataset.deadline;
    const text = [title, company, role, type, mode, deadline].join(' ');
    const match = !query || text.includes(query);
    card.classList.toggle('hidden', !match);
    if (match) visible += 1;
  });

  resultsCount.textContent = `Showing ${visible} of ${cards.length} listings`;
}

themeToggle.addEventListener('click', () => {
  const nextMode = document.body.classList.contains('light') ? 'dark' : 'light';
  setTheme(nextMode);
});

searchInput.addEventListener('input', updateResults);
window.addEventListener('DOMContentLoaded', () => {
  initTheme();
  updateResults();
});
