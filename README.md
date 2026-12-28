<img src="icon.png" alt="" width="90" align="right">

# Samsung Remote BN59-01303A

Telecomando per Windows con 44 tasti. Registra i segnali a infrarossi del telecomando fisico tramite un hub BroadLink e inviali dal PC. Puoi usare la vista completa o tenere sul desktop solo il telecomando.

<p>
  <img src="control.png" alt="Vista completa con il pannello di controllo" height="460">
  <img src="compact.png" alt="Vista compatta" height="460">
</p>

## Windows x64

[Scarica SamsungRemote.exe](https://github.com/ChromuSx/SamsungRemote/releases/latest/download/SamsungRemote.exe) · [Release e checksum](https://github.com/ChromuSx/SamsungRemote/releases/latest)

1. Salva il file in una cartella in cui puoi scrivere. Non serve installare Python.
2. Avvia **SamsungRemote.exe** e inserisci l’indirizzo IPv4 del BroadLink. Il PC e l’hub devono potersi raggiungere sulla rete locale.
3. Per aggiornare, chiudi l’app e sostituisci solo l’EXE. Per passare dalla versione Python puoi mettere l’EXE accanto a `remote.py`. Mantieni nella stessa cartella `signals.json`, `host.txt`, `window.json` e l’eventuale `off.b64`.

L’eseguibile non è firmato digitalmente. Windows potrebbe mostrare un avviso. Il file SHA-256 nella release consente di controllare l’integrità del download.

## Avvio dal codice sorgente

Servono Windows, Python con Tkinter, un hub BroadLink compatibile con l’apprendimento IR e il telecomando fisico. Il PC deve poter raggiungere l’hub sulla rete locale. L’app è stata provata con Python 3.14 e BroadLink RM Mini. Il progetto è indipendente da Samsung e BroadLink.

Apri PowerShell nella cartella del progetto ed esegui questi comandi.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\Avvia.cmd
```

Per gli avvii successivi basta fare doppio clic su **Avvia.cmd**. Le schermate mostrano un telecomando già configurato. Il repository non include i segnali registrati. Il pulsante **Spegni TV** compare solo se aggiungi un file facoltativo `off.b64` con un pacchetto IR BroadLink in Base64 per lo spegnimento.

## Registrazione e uso

1. In Registra seleziona un tasto o segui la sequenza proposta. Premi Avvia registrazione.
2. Quando compare ORA, punta il telecomando verso il BroadLink e premi una sola volta entro 25 secondi. Evita di puntarlo anche verso il televisore.
3. Scegli Salva e continua oppure Scarta e riprova. Puoi saltare tasti e riprendere in seguito.
4. In Controllo premi un tasto salvato per inviarlo. Verifica se il tasto Power alterna accensione e spegnimento sulla tua TV.

Conserva una copia di signals.json dopo la registrazione. Usa una sola finestra alla volta. Il controllo dei duplicati rileva solo pacchetti identici. Durante la registrazione evita altri comandi sullo stesso hub.

## Vista compatta

Usa la freccia sul bordo destro, Ctrl+B o il clic destro sul telecomando per nascondere e riaprire il pannello. In modalità compatta i tasti inviano i segnali alla TV. Riaprendo il pannello torni alla scheda precedente. Durante la registrazione o in attesa di conferma il pannello resta aperto. Si riapre anche in caso di errore.

## Ripristino della finestra

Alla chiusura normale, l’app salva in `window.json` posizione, dimensioni, stato massimizzato e visibilità del pannello. Se il monitor non è disponibile, la finestra viene riportata nell’area visibile. Per ripristinare la disposizione iniziale, chiudi l’app e rinomina `window.json`. Le registrazioni in `signals.json` restano indipendenti.

## Pressione prolungata

In modalità Controllo, anche nella vista compatta, tieni premuto VOL +, VOL −, CH + o CH −. La pressione prolungata inizia dopo 300 ms. L’intervallo minimo fra invii è di 320 ms per il volume e 480 ms per i canali. Il rilascio, l’uscita dal tasto o la perdita di focus fermano la ripetizione. Un segnale già in trasmissione può terminare. Un clic breve invia un solo comando. La modalità Registra non ripete i segnali.

## Struttura e test

- `remote.py` gestisce la comunicazione con il BroadLink, la registrazione e la ripetizione.
- `face.py` disegna i tasti con Pillow e gestisce gli eventi del mouse.
- `sidebar.py` e `window_ui.py` gestiscono il pannello, la finestra e le preferenze.

Esegui `.\.venv\Scripts\python.exe -m unittest -v` da una sessione Windows con desktop attivo. I test aprono finestre Tk e simulano il BroadLink senza inviare comandi alla TV.

## Creazione dell’eseguibile

Dopo aver creato `.venv` su Windows x64, esegui da PowerShell i comandi seguenti.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\build.cmd
```

PyInstaller crea `dist/SamsungRemote.exe`. L’icona Windows è già nel repository. Per rigenerarla esegui `.\.venv\Scripts\python.exe make_icon.py`.

## Licenza

Il codice del progetto è distribuito con [licenza MIT](LICENSE). I marchi dei rispettivi titolari e le licenze delle dipendenze restano separati.
