(() => {
  const lyrics = document.getElementById('lyrics');
  if (!lyrics) return;

  const controls = document.createElement('section');
  controls.className = 'music-controls';
  controls.hidden = true;

  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = 'Stwórz utwór z wokalem';

  const note = document.createElement('p');
  note.textContent = 'Generowanie wymaga planu ElevenLabs z dostępem do Music API i może zużyć kredyty.';

  const status = document.createElement('p');
  status.setAttribute('aria-live', 'polite');

  const audio = document.createElement('audio');
  audio.controls = true;
  audio.hidden = true;

  const download = document.createElement('a');
  download.textContent = 'Pobierz utwór MP3';
  download.hidden = true;

  const style = document.createElement('style');
  style.textContent = `
    .music-controls{display:grid;gap:10px;margin-top:12px}
    .music-controls button{border:0;border-radius:12px;padding:13px 15px;background:#eebf58;color:#321b1b;font-size:16px;font-weight:850;cursor:pointer}
    .music-controls button:disabled{opacity:.65;cursor:wait}
    .music-controls p{margin:0;color:#ffe8b2;font-size:13px}
    .music-controls audio{width:100%}
    .music-controls a{color:#ffe0a1;font-weight:750}
  `;
  document.head.append(style);

  controls.append(button, note, status, audio, download);
  lyrics.insertAdjacentElement('afterend', controls);

  const notice = document.querySelector('.notice');
  if (notice) {
    notice.textContent = 'Po wygenerowaniu tekstu możesz stworzyć utwór z wokalem. Generowanie wymaga aktywnego planu ElevenLabs Music i może zużyć kredyty.';
  }

  let audioUrl = '';
  let requestId = 0;
  let activeController = null;

  function clearAudio() {
    requestId += 1;
    if (activeController) activeController.abort();
    activeController = null;
    button.disabled = false;
    if (audioUrl) URL.revokeObjectURL(audioUrl);
    audioUrl = '';
    audio.removeAttribute('src');
    audio.hidden = true;
    download.removeAttribute('href');
    download.hidden = true;
    status.textContent = '';
  }

  async function createMusic() {
    const raw = lyrics.textContent.trim();
    const marker = '\n\nStyl muzyczny: ';
    const styleStart = raw.lastIndexOf(marker);
    const songLyrics = (styleStart < 0 ? raw : raw.slice(0, styleStart)).trim();
    const musicStyle = styleStart < 0 ? '' : raw.slice(styleStart + marker.length).trim();
    const currentRequestId = ++requestId;
    const controller = new AbortController();
    activeController = controller;
    button.disabled = true;
    audio.hidden = true;
    download.hidden = true;
    if (audioUrl) URL.revokeObjectURL(audioUrl);
    audioUrl = '';
    status.textContent = 'Tworzę utwór z wokalem. To może chwilę potrwać...';

    try {
      const response = await fetch('/api/music', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({lyrics: songLyrics, style: musicStyle}),
        signal: controller.signal
      });
      if (!response.ok) {
        const data = await response.json();
        throw new Error(data.error || 'Nie udało się wygenerować muzyki.');
      }

      const blob = await response.blob();
      if (currentRequestId !== requestId) return;
      audioUrl = URL.createObjectURL(blob);
      audio.src = audioUrl;
      audio.hidden = false;
      download.href = audioUrl;
      download.download = 'piosenka-' + new Date().toISOString().replace(/[:.]/g, '-') + '.mp3';
      download.hidden = false;
      status.textContent = 'Utwór jest gotowy. Możesz go odsłuchać lub pobrać.';
    } catch (error) {
      if (currentRequestId !== requestId || error.name === 'AbortError') return;
      status.textContent = error.message || 'Nie udało się wygenerować muzyki.';
    } finally {
      if (currentRequestId === requestId) {
        activeController = null;
        button.disabled = false;
      }
    }
  }

  button.addEventListener('click', createMusic);
  document.querySelectorAll('.occasion').forEach((occasion) => {
    occasion.addEventListener('click', clearAudio);
  });

  const observer = new MutationObserver(() => {
    controls.hidden = lyrics.hidden || !lyrics.textContent.trim();
    if (lyrics.hidden) clearAudio();
  });
  observer.observe(lyrics, {attributes: true, attributeFilter: ['hidden'], childList: true});
  controls.hidden = lyrics.hidden || !lyrics.textContent.trim();
})();
