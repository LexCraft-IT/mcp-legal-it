---
name: sentenza
description: Leggi il testo integrale di una sentenza di Cassazione
argument-hint: "[numero e anno della sentenza, es. Cass. 100/2024]"
tools: leggi_sentenza, cerca_giurisprudenza
---

Usa `leggi_sentenza` per recuperare il testo integrale della sentenza.

Se l'utente ha fornito numero e anno (es. "Cass. 100/2024"), chiama direttamente con quei parametri.
Se mancano dati, chiedi numero e anno. Se l'utente non ha il numero ma solo un tema, suggerisci di cercarla prima con `cerca_giurisprudenza`.

Presenta: estremi, dispositivo e parti salienti della motivazione. Se la risposta dice «Testo incompleto alla fonte», avvisa
l'utente per prima cosa, dagli il collegamento al PDF ufficiale e non dedurre né completare l'esito.
