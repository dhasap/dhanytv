// nav.js — logika navigasi kecil yang bisa diuji tanpa DOM.

/**
 * Tentukan aksi saat tombol kategori (sidebar/chip) ditekan.
 * Mengembalikan { hash } bila halaman harus pindah lewat hashchange, atau
 * { render: true } bila cukup render ulang beranda di tempat.
 *
 * Dulu semua tombol memasang location.hash = ''. Dari "#/" atau "#/favorit"
 * itu memicu hashchange -> route() mereset filter "__fav" ke "all", sehingga
 * tombol "★ Favorit" malah menampilkan semua channel.
 */
export function groupClickAction(group, currentHash) {
  const h = String(currentHash || '').replace(/^#\/?/, '');
  if (group === '__fav') return h === 'favorit' ? { render: true } : { hash: '#/favorit' };
  return h ? { hash: '#/' } : { render: true };
}

/** Tema berikutnya saat tombol tema ditekan: kebalikan dari yang aktif. */
export function nextTheme(isLight) {
  return isLight ? 'dark' : 'light';
}
