const API_BASE = 'http://10.20.76.142:4000/api/books';

let currentPage = 1;
let currentQuery = '';
const bookGrid = document.getElementById('bookGrid');
const totalCountEl = document.getElementById('totalCount');
const pageInfoEl = document.getElementById('pageInfo');
const prevPageBtn = document.getElementById('prevPage');
const nextPageBtn = document.getElementById('nextPage');
const searchForm = document.getElementById('searchForm');
const searchInput = document.getElementById('searchInput');

document.getElementById('year').textContent = new Date().getFullYear();

async function fetchBooks(page = 1, q = '') {
  const params = new URLSearchParams({ page });
  if (q) params.append('q', q);
  

  const res = await fetch(`${API_BASE}?${params}`);
  return res.json();
}

function createBookCard(book) {
  const card = document.createElement('article');
  card.className = 'book-card';

  card.innerHTML = `
    <img class="book-cover" src="${book.coverImageUrl}" />
    <h2 class="book-title">${book.title}</h2>
    <p class="book-author">${book.author}</p>
    <p class="book-year">Public Domain</p>

    <div class="book-actions">
      <a class="btn-read" href="${book.fileUrl}" target="_blank">Read</a>
      <button class="btn-details" onclick="window.location.href='/book.html?id=${book.id}'">Details</button>
    </div>
  `;

  return card;
}

async function renderBooks() {
  const result = await fetchBooks(currentPage, currentQuery);
  const { data: books, total, totalPages, page } = result;

  bookGrid.innerHTML = '';
  books.forEach(book => {
    bookGrid.appendChild(createBookCard(book));
  });

  totalCountEl.textContent = `Total books: ${total}`;
  pageInfoEl.textContent = `Page ${page} of ${totalPages}`;

  prevPageBtn.disabled = page <= 1;
  nextPageBtn.disabled = page >= totalPages;
}

searchForm.addEventListener('submit', e => {
  e.preventDefault();
  currentQuery = searchInput.value.trim();
  currentPage = 1;
  renderBooks();
});

prevPageBtn.onclick = () => {
  if (currentPage > 1) {
    currentPage--;
    renderBooks();
  }
};

nextPageBtn.onclick = () => {
  currentPage++;
  renderBooks();
};

renderBooks();
