#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Apply Sue's approved content review to classic boards and all five level pools."""
import json, re, hashlib, copy, sys
from collections import defaultdict
from pathlib import Path

EXPORT = Path('/tmp/igq-export.json')
PATCHED = Path('/tmp/igq-patched.json')
REPORT = Path('/tmp/igq-review-report.json')

def clue(q, a, h, *w):
    return {'q': q, 'a': a, 'h': h, 'w': list(w)}

def nid(*parts):
    h = hashlib.sha1('|'.join(parts).encode('utf-8')).hexdigest()
    return 'c' + h[:11]

# ---------------------------------------------------------------------------
# Classic main 500s (boards 0-4) — production / sentence building
# ---------------------------------------------------------------------------
MAIN_500 = {
(0, 0): clue(
    'Come si dice a un amico: «Best wishes!»?',
    'Tanti auguri!',
    'A greeting for a birthday or a special day: tanti auguri.',
    'Tanti anni!', 'Tanti regali!'),
(0, 1): clue(
    'Come si dice: «On January 6 the Befana arrives»?',
    'Il 6 gennaio arriva la Befana.',
    'L’Epifania is January 6; la Befana arrives that day.',
    'Il 6 gennaio arriva Babbo Natale.', 'Il 25 dicembre arriva la Befana.'),
(0, 2): clue(
    'Come si dice: «The Easter cake shaped like a dove is the colomba»?',
    'Il dolce di Pasqua a forma di colomba si chiama la colomba.',
    'Colomba is the Easter cake shaped like a dove, not panettone.',
    'Il dolce di Pasqua a forma di colomba si chiama il panettone.',
    'Il dolce di Natale a forma di colomba si chiama la colomba.'),
(0, 3): clue(
    'Come si dice: «In my family we eat turkey and lasagna at Thanksgiving»?',
    'Nella mia famiglia mangiamo il tacchino e la lasagna a Thanksgiving.',
    'Start with «Nella mia famiglia…» and use mangiamo.',
    'Nella mia famiglia mangiamo il pesce e la lasagna a Thanksgiving.',
    'Mangiamo il tacchino e la lasagna la mia famiglia a Thanksgiving.'),
(0, 4): clue(
    'Come si dice prima di mangiare: «Enjoy your meal!»?',
    'Buon appetito!',
    'What Italians say as everyone sits down to eat.',
    'Buon compleanno!', 'Buon viaggio!'),
(0, 5): clue(
    'Come si dice: «I never eat pizza with pineapple»?',
    'Non mangio mai la pizza con l’ananas.',
    'Mai goes with non: non + verb + mai.',
    'Non mangio sempre la pizza con l’ananas.',
    'Mangio mai la pizza con l’ananas.'),
(1, 0): clue(
    'Come si dice: «How do you say book in Italian?»?',
    'Come si dice «book» in italiano?',
    'The class phrase for asking a word: Come si dice…?',
    'Come si scrive «book» in italiano?', 'Che cosa significa «book» in italiano?'),
(1, 1): clue(
    'Come si dice: «The teacher writes on the board»?',
    'L’insegnante scrive sulla lavagna.',
    'Use sulla lavagna (on the board), not sul libro.',
    'L’insegnante scrive sul libro.', 'L’insegnante scrive nella lavagna.'),
(1, 2): clue(
    'Come si dice: «In PE class I run and I play»?',
    'Nella lezione di ginnastica corro e gioco.',
    'Ginnastica is PE; use the io forms corro and gioco.',
    'Nella lezione di scienze corro e gioco.', 'Nella lezione di ginnastica corre e gioca.'),
(1, 3): clue(
    'Come si dice: «We listen to the lesson»?',
    'Ascoltiamo la lezione.',
    'Noi form of ascoltare: ascoltiamo (not ascoltate).',
    'Ascoltate la lezione.', 'Ascoltiamo il lezione.'),
(1, 4): clue(
    'Come si dice: «School ends in the afternoon»?',
    'La scuola finisce nel pomeriggio.',
    'Use nel pomeriggio for “in the afternoon.”',
    'La scuola finisce nella mattina.', 'La scuola finisce il pomeriggio.'),
(1, 5): clue(
    'Come si dice: «The cafeteria is where we eat at school»?',
    'La mensa è dove si mangia a scuola.',
    'Mensa is the school cafeteria; feminine: la mensa.',
    'La ricreazione è dove si mangia a scuola.', 'Il mensa è dove si mangia a scuola.'),
(2, 0): clue(
    'Come si dice: «In the museum I see paintings and statues»?',
    'Nel museo vedo quadri e statue.',
    'Use nel museo and the io form vedo.',
    'Nel negozio vedo quadri e statue.', 'Nel museo vedi quadri e statue.'),
(2, 1): clue(
    'Come si dice: «I’m going to the restaurant to eat in town»?',
    'Vado al ristorante per mangiare in città.',
    'Andare a + il = al ristorante.',
    'Vado il ristorante per mangiare in città.', 'Vado alla ristorante per mangiare in città.'),
(2, 2): clue(
    'Come si dice: «The sea to the southeast, near Calabria, is the Ionian Sea»?',
    'Il mare a sud-est, vicino alla Calabria, è il mar Ionio.',
    'The Ionian Sea is il mar Ionio, near Calabria.',
    'Il mare a sud-est, vicino alla Calabria, è il mar Tirreno.',
    'Il mare a sud-est, vicino alla Calabria, è il mare Adriatico.'),
(2, 3): clue(
    'Come si dice: «Sardinia is the second-biggest island in Italy»?',
    'La Sardegna è la seconda isola più grande d’Italia.',
    'Sicily is first; Sardinia (la Sardegna) is second.',
    'La Sicilia è la seconda isola più grande d’Italia.',
    'Il Sardegna è la seconda isola più grande d’Italia.'),
(2, 4): clue(
    'Come si dice: «In the flag, green stands for the hills and the plains»?',
    'Nella bandiera, il verde rappresenta le colline e le pianure.',
    'Green = hills and plains; white = the snowy mountains; red = blood or passion.',
    'Nella bandiera, il verde rappresenta i monti e il mare.',
    'Nella bandiera, il bianco rappresenta le colline e le pianure.'),
(2, 5): clue(
    'Come si dice: «Vesuvius is near Naples»?',
    'Il Vesuvio è vicino a Napoli.',
    'Vicino a + city: vicino a Napoli.',
    'Il Vesuvio è vicino a Roma.', 'Il Vesuvio è vicino al Napoli.'),
(3, 0): clue(
    'Come si dice: «My aunt’s children are my cousins»?',
    'I figli di mia zia sono i miei cugini.',
    'The children of an aunt or uncle are i cugini.',
    'I figli di mia zia sono i miei zii.', 'I figli di mia zia sono i miei fratelli.'),
(3, 1): clue(
    'Come si dice: «My mother’s son is my brother»?',
    'Il figlio di mia madre è mio fratello.',
    'Mio fratello is masculine singular (not mia).',
    'Il figlio di mia madre è mio cugino.', 'Il figlio di mia madre è mia fratello.'),
(3, 2): clue(
    'Come si dice: «I eat bread with cheese»?',
    'Mangio il pane con il formaggio.',
    'Pane and formaggio are both masculine: il pane, il formaggio.',
    'Mangio il pane con la formaggio.', 'Mangio la pane con il formaggio.'),
(3, 3): clue(
    'Come si dice: «For pizza we use red tomato»?',
    'Per la pizza si usa il pomodoro rosso.',
    'Pomodoro is masculine: il pomodoro.',
    'Per la pizza si usa la pomodoro rossa.', 'Per la pizza si usa il pomodoro verde.'),
(3, 4): clue(
    'Come si dice: «After the first course there is the second course»?',
    'Dopo il primo c’è il secondo.',
    'A meal often goes antipasto, primo, secondo, then dolce.',
    'Dopo il primo c’è l’antipasto.', 'Dopo la primo c’è il secondo.'),
(3, 5): clue(
    'Come si dice: «I’m hungry!»?',
    'Ho fame!',
    'Hunger uses avere: ho fame, never sono fame.',
    'Sono fame!', 'Ho la fame!'),
(4, 0): clue(
    'Come si dice: «When it snows, there is snow»?',
    'Quando nevica, c’è la neve.',
    'Nevicare = to snow; la neve is the noun “snow.”',
    'Quando piove, c’è la neve.', 'Quando nevica, c’è la pioggia.'),
(4, 1): clue(
    'Come si dice: «December is the month before January»?',
    'Dicembre è il mese prima di gennaio.',
    'Prima di = before; dopo = after.',
    'Dicembre è il mese prima di febbraio.', 'Dicembre è il mese dopo gennaio.'),
(4, 2): clue(
    'Come si dice: «The week has seven days»?',
    'La settimana ha sette giorni.',
    'Use avere for “has”: la settimana ha…, not è.',
    'La settimana è sette giorni.', 'La settimana ha sei giorni.'),
(4, 3): clue(
    'Come si dice: «They wait for the bus»?',
    'Aspettano l’autobus.',
    'Loro of aspettare is aspettano; autobus takes l’.',
    'Aspettate l’autobus.', 'Aspettano il autobus.'),
(4, 4): clue(
    'Come si dice: «She can sing»?',
    'Lei può cantare.',
    'Potere, lei: può + infinitive.',
    'Lei deve cantare.', 'Lei puoi cantare.'),
(4, 5): clue(
    'Come si dice: «Do you like to listen to music?»?',
    'Ti piace ascoltare la musica?',
    'Ti piace + infinitive (ascoltare), not a conjugated verb.',
    'Ti piacciono ascoltare la musica?', 'Ti piace ascolti la musica?'),
}

# Targeted lower-row classic fixes (move easy 500s down / fix verbs / reduce significa)
# (board, cat, row) -> clue
MAIN_OTHER = {
# Board 4 Verbi in -are: drop “significa parlare”; add studiare / ascoltare / comprare
(4, 3, 0): clue(
    'Io ___ italiano. (parlare)',
    'parlo',
    'Regular -are, io: drop -are and add -o: parlo.',
    'parla', 'parliamo'),
(4, 3, 1): clue(
    'Tu ___ il pane. (comprare)',
    'compri',
    'Regular -are, tu: drop -are and add -i: compri, not compra.',
    'compra', 'compro'),
(4, 3, 2): clue(
    'Noi ___ la musica. (ascoltare)',
    'ascoltiamo',
    'Regular -are, noi: drop -are and add -iamo: ascoltiamo.',
    'ascoltate', 'ascoltano'),
(4, 3, 3): clue(
    'Loro ___ storia. (studiare)',
    'studiano',
    'Regular -are, loro: studiano (the i of studiare stays).',
    'studiamo', 'studiate'),
# Board 0: park the old short 500 fills at 200 when useful
(0, 0, 1): clue(
    'Tanti ___! (best wishes)',
    'auguri',
    'The set phrase for “best wishes” is tanti auguri.',
    'anni', 'regali'),
}

# 500-point alternates for boards 0-4 (two per cell)
ALTS_500 = {
(0, 0): [
    clue('Come si dice: «Happy New Year!»?', 'Buon anno!', 'January 1 greeting: Buon anno!', 'Buon compleanno!', 'Buona Pasqua!'),
    clue('Come si dice a un amico nel giorno del compleanno: «Happy birthday!»?', 'Buon compleanno!', 'Birthday greeting: Buon compleanno!', 'Buon anno!', 'Tanti anni!'),
],
(0, 1): [
    clue('Come si dice: «At Christmas children write a letter to Santa»?', 'A Natale i bambini scrivono una lettera a Babbo Natale.', 'Babbo Natale is Santa.', 'A Natale i bambini scrivono una lettera alla Befana.', 'A Pasqua i bambini scrivono una lettera a Babbo Natale.'),
    clue('Come si dice: «Struffoli are little honey balls, typical of Naples at Christmas»?', 'Gli struffoli sono palline di miele, tipiche di Napoli a Natale.', 'Struffoli are a Neapolitan Christmas sweet.', 'I cannoli sono palline di miele, tipiche di Napoli a Natale.', 'Gli struffoli sono palline di miele, tipiche di Milano a Natale.'),
],
(0, 2): [
    clue('Come si dice: «A famous Italian Carnival is in Venice, the city of canals»?', 'Un famoso Carnevale italiano è a Venezia, la città dei canali.', 'Venice is famous for Carnival and canals.', 'Un famoso Carnevale italiano è a Milano, la città dei canali.', 'Un famoso Carnevale italiano è a Napoli, la città dei canali.'),
    clue('Come si dice: «The Easter egg has a surprise inside»?', 'L’uovo di Pasqua ha una sorpresa dentro.', 'Italian Easter eggs hide a little gift (una sorpresa).', 'L’uovo di Pasqua ha una sorella dentro.', 'L’uovo di Natale ha una sorpresa dentro.'),
],
(0, 3): [
    clue('Come si dice: «The day after Thanksgiving we eat leftovers»?', 'Il giorno dopo Thanksgiving mangiamo gli avanzi.', 'Avanzi = leftovers, not auguri.', 'Il giorno dopo Thanksgiving mangiamo gli auguri.', 'Il giorno dopo Thanksgiving mangiamo i regali.'),
    clue('Come si dice: «Mashed potatoes are soft and we eat them with turkey»?', 'Il purè di patate è morbido e si mangia con il tacchino.', 'Purè di patate = mashed potatoes.', 'Il pane di patate è morbido e si mangia con il tacchino.', 'Il purè di patate è morbido e si mangia con il pesce.'),
],
(0, 4): [
    clue('Come si dice: «The tablecloth covers the table»?', 'La tovaglia copre la tavola.', 'Tovaglia = tablecloth; tovagliolo = napkin.', 'Il tovagliolo copre la tavola.', 'La forchetta copre la tavola.'),
    clue('Come si dice: «At the table I wipe my mouth with the napkin»?', 'A tavola mi pulisco la bocca con il tovagliolo.', 'Tovagliolo is the napkin.', 'A tavola mi pulisco la bocca con la tovaglia.', 'A tavola mi pulisco la bocca con il bicchiere.'),
],
(0, 5): [
    clue('Come si dice: «I eat ice cream once a week»?', 'Mangio il gelato una volta alla settimana.', 'Una volta = once; due volte = twice.', 'Mangio il gelato due volte alla settimana.', 'Mangio il gelato una volta al mese.'),
    clue('Come si dice: «I go to the movies twice a month»?', 'Vado al cinema due volte al mese.', 'Due volte al mese = twice a month.', 'Vado al cinema due giorni al mese.', 'Vado al cinema due volte all’anno.'),
],
(1, 0): [
    clue('Come si dice: «I have a question»?', 'Ho una domanda.', 'Domanda = question; use avere: ho una domanda.', 'Sono una domanda.', 'Ho un domanda.'),
    clue('Come si dice: «Yes, I understood!»?', 'Sì, ho capito!', 'Capire in the passato prossimo with avere: ho capito.', 'Sì, ho detto!', 'Sì, sono capito!'),
],
(1, 1): [
    clue('Come si dice: «The dictionary is a book with words and definitions»?', 'Il dizionario è un libro con le parole e le definizioni.', 'Dizionario = dictionary.', 'Il quaderno è un libro con le parole e le definizioni.', 'La dizionario è un libro con le parole e le definizioni.'),
    clue('Come si dice: «I put pens and pencils in the pencil case»?', 'Metto le penne e le matite nell’astuccio.', 'Astuccio = pencil case; nell’ before a vowel.', 'Metto le penne e le matite nella lavagna.', 'Metto le penne e le matite nel astuccio.'),
],
(1, 2): [
    clue('Come si dice: «In history class I study ancient Rome and events of the past»?', 'Nella lezione di storia studio Roma antica e gli eventi del passato.', 'Storia = history.', 'Nella lezione di arte studio Roma antica e gli eventi del passato.', 'Nella lezione di storia studi Roma antica e gli eventi del passato.'),
    clue('Come si dice: «In geography class I study cities, rivers, and seas»?', 'Nella lezione di geografia studio le città, i fiumi e i mari.', 'Geografia = geography.', 'Nella lezione di matematica studio le città, i fiumi e i mari.', 'Nella lezione di geografia studi le città, i fiumi e i mari.'),
],
(1, 3): [
    clue('Come si dice: «You all study in class»?', 'Voi studiate in classe.', 'Voi of studiare is studiate, not studiamo.', 'Noi studiamo in classe.', 'Loro studiano in classe.'),
    clue('Come si dice: «They do the homework»?', 'Loro fanno i compiti.', 'Fare is irregular: loro fanno.', 'Voi fate i compiti.', 'Loro fate i compiti.'),
],
(1, 4): [
    clue('Come si dice: «I arrive at school late because the bus is late»?', 'Arrivo a scuola tardi perché l’autobus è in ritardo.', 'Tardi = late (adverb).', 'Arrivo a scuola presto perché l’autobus è in ritardo.', 'Arrivo a scuola tardi perché l’autobus è in anticipo.'),
    clue('Come si dice: «Breakfast is the first meal of the day»?', 'La colazione è il primo pasto della giornata.', 'Pasto = meal; colazione is breakfast.', 'La colazione è la prima lezione della giornata.', 'La colazione è il primo festa della giornata.'),
],
(1, 5): [
    clue('Come si dice: «The report card has the grades for every subject»?', 'La pagella ha i voti di tutte le materie.', 'Pagella = report card; voti = grades.', 'La lavagna ha i voti di tutte le materie.', 'Il pagella ha i voti di tutte le materie.'),
    clue('Come si dice: «The exam is the written test in a subject»?', 'L’esame è la prova scritta di una materia.', 'Esame = exam; use l’ before a vowel.', 'Lo zaino è la prova scritta di una materia.', 'Il esame è la prova scritta di una materia.'),
],
(2, 0): [
    clue('Come si dice: «The traffic light is red, yellow, and green»?', 'Il semaforo è rosso, giallo e verde.', 'Semaforo = traffic light.', 'Il ponte è rosso, giallo e verde.', 'La semaforo è rosso, giallo e verde.'),
    clue('Come si dice: «The Colosseum is the ancient arena in Rome»?', 'Il Colosseo è l’arena antica di Roma.', 'Colosseo, in Rome, not the Duomo.', 'Il Duomo è l’arena antica di Roma.', 'Il Vaticano è l’arena antica di Roma.'),
],
(2, 1): [
    clue('Come si dice: «I’m going to the post office to send a letter»?', 'Vado alla posta per spedire una lettera.', 'Posta = post office; andare alla posta.', 'Vado alla banca per spedire una lettera.', 'Vado al posta per spedire una lettera.'),
    clue('Come si dice: «I’m going to the gelato shop to buy ice cream»?', 'Vado in gelateria per comprare il gelato.', 'Shops in -eria often take in: in gelateria, in libreria.', 'Vado in libreria per comprare il gelato.', 'Vado al gelateria per comprare il gelato.'),
],
(2, 2): [
    clue('Come si dice: «All the seas of Italy are part of the Mediterranean»?', 'Tutti i mari d’Italia fanno parte del mar Mediterraneo.', 'Italy’s seas belong to the Mediterranean.', 'Tutti i mari d’Italia fanno parte del mar Rosso.', 'Tutti i mari d’Italia fanno parte del mar Nero.'),
    clue('Come si dice: «The Strait of Messina is between Sicily and Calabria»?', 'Lo stretto di Messina è tra la Sicilia e la Calabria.', 'Messina, not Genova or Venezia.', 'Lo stretto di Genova è tra la Sicilia e la Calabria.', 'Lo stretto di Venezia è tra la Sicilia e la Calabria.'),
],
(2, 3): [
    clue('Come si dice: «Naples is in Campania»?', 'Napoli è in Campania.', 'Napoli is the capital of Campania.', 'Napoli è in Toscana.', 'Napoli è in Veneto.'),
    clue('Come si dice: «Florence is in Tuscany»?', 'Firenze è in Toscana.', 'Firenze is the capital of Tuscany.', 'Firenze è in Campania.', 'Firenze è in Veneto.'),
],
(2, 4): [
    clue('Come si dice: «The tricolor has the colors green, white, and red»?', 'Il tricolore ha i colori verde, bianco e rosso.', 'Green, white, red — not blue or yellow.', 'Il tricolore ha i colori verde, bianco e blu.', 'Il tricolore ha i colori verde, bianco e giallo.'),
    clue('Come si dice: «The tricolor is the flag of the Italian Republic»?', 'Il tricolore è la bandiera della Repubblica Italiana.', 'Italy is a republic: la Repubblica Italiana.', 'Il tricolore è la bandiera della festa italiana.', 'Il tricolore è la bandiera della scuola italiana.'),
],
(2, 5): [
    clue('Come si dice: «The city of Juliet and Romeo is Verona»?', 'La città di Giulietta e Romeo è Verona.', 'Shakespeare’s story is set in Verona.', 'La città di Giulietta e Romeo è Pisa.', 'La città di Giulietta e Romeo è Bari.'),
    clue('Come si dice: «The Rialto Bridge is in Venice»?', 'Il ponte di Rialto è a Venezia.', 'Rialto is the famous bridge in Venice.', 'Il ponte di Rialto è a Firenze.', 'Il ponte di Rialto è a Roma.'),
],
(3, 0): [
    clue('Come si dice: «My brother and my sister are my siblings»?', 'Mio fratello e mia sorella sono i miei fratelli.', 'Fratelli can mean brothers, or brothers and sisters together.', 'Mio fratello e mia sorella sono i miei cugini.', 'Mio fratello e mia sorella sono i miei zii.'),
    clue('Come si dice: «My uncle’s son is my cousin»?', 'Il figlio di mio zio è mio cugino.', 'The child of an uncle is a cousin, not a brother.', 'Il figlio di mio zio è mio fratello.', 'Il figlio di mio zio è mio nonno.'),
],
(3, 1): [
    clue('Come si dice: «My aunt’s name is Maria»?', 'Mia zia si chiama Maria.', 'Zia is feminine: mia zia, not mio zia.', 'Mio zia si chiama Maria.', 'Miei zia si chiama Maria.'),
    clue('Come si dice: «Our family is big»?', 'La nostra famiglia è grande.', 'Famiglia is feminine: la nostra famiglia.', 'Il nostro famiglia è grande.', 'Le nostre famiglia è grande.'),
],
(3, 2): [
    clue('Come si dice: «The first course is a pasta or rice dish, before the meat»?', 'Il primo è un piatto di pasta o di riso, prima della carne.', 'Primo = first course (pasta or rice).', 'Il secondo è un piatto di pasta o di riso, prima della carne.', 'Il dolce è un piatto di pasta o di riso, prima della carne.'),
    clue('Come si dice: «The second course is the dish with meat or fish»?', 'Il secondo è il piatto con la carne o il pesce.', 'Secondo = meat or fish course.', 'Il primo è il piatto con la carne o il pesce.', 'L’antipasto è il piatto con la carne o il pesce.'),
],
(3, 3): [
    clue('Come si dice: «Carrots are orange and they are good for the eyes»?', 'Le carote sono arancioni e fanno bene agli occhi.', 'Carote is feminine plural: le carote.', 'Le patate sono arancioni e fanno bene agli occhi.', 'I carote sono arancioni e fanno bene agli occhi.'),
    clue('Come si dice: «Eggs are white and yellow and we eat them at breakfast»?', 'Le uova sono bianche e gialle e si mangiano a colazione.', 'Uovo / le uova (irregular plural).', 'Le mele sono bianche e gialle e si mangiano a colazione.', 'I uova sono bianchi e gialli e si mangiano a colazione.'),
],
(3, 4): [
    clue('Come si dice: «The cook cooks at the restaurant»?', 'Il cuoco cucina al ristorante.', 'Cuoco = cook; cameriere = waiter.', 'Il cameriere cucina al ristorante.', 'Il preside cucina al ristorante.'),
    clue('Come si dice: «The waiter brings the plates to the tables»?', 'Il cameriere porta i piatti ai tavoli.', 'Cameriere brings food; the cuoco cooks it.', 'Il cuoco porta i piatti ai tavoli.', 'Il preside porta i piatti ai tavoli.'),
],
(3, 5): [
    clue('Come si dice: «I would like a glass of water, please»?', 'Vorrei un bicchiere d’acqua, per favore.', 'Bicchiere is masculine: un bicchiere.', 'Vorrei un piatto d’acqua, per favore.', 'Vorrei una bicchiere d’acqua, per favore.'),
    clue('Come si dice: «I like to eat with friends»?', 'Mi piace mangiare con gli amici.', 'Con = with; con gli amici (gli before amici).', 'Mi piace mangiare per gli amici.', 'Mi piace mangiare da gli amici.'),
],
(4, 0): [
    clue('Come si dice: «Blue is the color of a clear sky»?', 'L’azzurro è il colore del cielo sereno.', 'Azzurro is the blue of a clear sky.', 'Il verde è il colore del cielo sereno.', 'Il rosso è il colore del cielo sereno.'),
    clue('Come si dice: «The sun gives light and warmth in the sky»?', 'Il sole fa luce e caldo nel cielo.', 'Sole = sun.', 'Il vento fa luce e caldo nel cielo.', 'Il ghiaccio fa luce e caldo nel cielo.'),
],
(4, 1): [
    clue('Come si dice: «In summer kids go to the beach and they don’t go to school»?', 'In estate i ragazzi vanno al mare e non vanno a scuola.', 'Estate is summer; andare al mare.', 'In inverno i ragazzi vanno al mare e non vanno a scuola.', 'In autunno i ragazzi vanno al mare e non vanno a scuola.'),
    clue('Come si dice: «In winter it is cold and there is snow»?', 'In inverno fa freddo e c’è la neve.', 'Inverno = winter; fa freddo, c’è la neve.', 'In estate fa freddo e c’è la neve.', 'In primavera fa freddo e c’è la neve.'),
],
(4, 2): [
    clue('Come si dice: «The weekend is Saturday and Sunday»?', 'Il fine settimana è sabato e domenica.', 'Fine settimana = sabato e domenica.', 'Il fine settimana è sabato e venerdì.', 'Il fine settimana è sabato e lunedì.'),
    clue('Come si dice: «A year has twelve months»?', 'Un anno ha dodici mesi.', 'Use avere: un anno ha dodici mesi.', 'Un anno è dodici mesi.', 'Un anno ha dodici settimane.'),
],
(4, 3): [
    clue('Come si dice: «We swim in the pool»?', 'Nuotiamo in piscina.', 'Noi of nuotare is nuotiamo.', 'Nuotate in piscina.', 'Nuotano in piscina.'),
    clue('Come si dice: «They sing a song»?', 'Cantano una canzone.', 'Loro of cantare is cantano.', 'Cantate una canzone.', 'Cantiamo una canzone.'),
],
(4, 4): [
    clue('Come si dice: «You want to eat pizza»?', 'Tu vuoi mangiare la pizza.', 'Volere, tu: vuoi + infinitive.', 'Io voglio mangiare la pizza.', 'Lui vuole mangiare la pizza?'),
    clue('Come si dice: «He wants to sing»?', 'Lui vuole cantare.', 'Volere, lui: vuole + infinitive, not vuoi.', 'Lui vuoi cantare.', 'Loro vogliono cantare.'),
],
(4, 5): [
    clue('Come si dice: «I like to swim in the pool»?', 'Mi piace nuotare in piscina.', 'Mi piace + infinitive; in piscina.', 'Mi piace nuotare in biblioteca.', 'Mi piace nuotare in cucina.'),
    clue('Come si dice: «I like to play volleyball»?', 'Mi piace giocare a pallavolo.', 'Sports often take a: giocare a pallavolo, a calcio.', 'Mi piace giocare di pallavolo.', 'Mi piace giocare in pallavolo.'),
],
}

# Midterm board (index 5): full category rebuild
MIDTERM_NAMES = [
    'Articoli: il, la, lo, l’',
    'Articoli: plurali',
    'Un, una, uno, un’ (a/an)',
    'Verbi -are: parlare e studiare',
    'Dialoghi: supermercato e weekend',
    'Vocabolario e la mia vita',
]

MIDTERM_MAIN = [
# Articoli singular
[
    clue('___ libro è sul banco.', 'Il', 'Most masculine singular nouns take il: il libro.', 'La', 'Lo'),
    clue('___ penna è nuova.', 'La', 'Feminine singular nouns take la: la penna.', 'Il', 'Lo'),
    clue('___ amico è simpatico.', 'L’', 'Use l’ before a vowel: l’amico, l’isola.', 'Il', 'Lo'),
    clue('___ studente è in classe.', 'Lo', 'Use lo before s+consonant or z: lo studente, lo zaino — not il studente.', 'Il', 'La'),
    clue('Come si dice: «The students (boys) are in class»?', 'Gli studenti sono in classe.', 'The plural of lo studente is gli studenti, not i studenti.', 'I studenti sono in classe.', 'Le studenti sono in classe.'),
],
# Plural articles
[
    clue('Il plurale di «il libro» è…', 'i libri', 'il → i: il libro, i libri.', 'le libri', 'gli libri'),
    clue('Il plurale di «la penna» è…', 'le penne', 'la → le: la penna, le penne.', 'i penne', 'gli penne'),
    clue('Il plurale di «lo zaino» è…', 'gli zaini', 'lo → gli: lo zaino, gli zaini (not i zaini).', 'i zaini', 'le zaini'),
    clue('Il plurale di «l’amico» è…', 'gli amici', 'l’ (vowel) becomes gli in the plural: gli amici.', 'i amici', 'le amici'),
    clue('Come si dice: «The boys are nice»?', 'I ragazzi sono simpatici.', 'Ragazzo takes il / i, not lo / gli: i ragazzi, not gli ragazzi.', 'Gli ragazzi sono simpatici.', 'Le ragazzi sono simpatici.'),
],
# a/an
[
    clue('Ho ___ libro.', 'un', 'Masculine words like libro take un.', 'una', 'uno'),
    clue('Ho ___ penna.', 'una', 'Feminine words like penna take una.', 'un', 'uno'),
    clue('Ho ___ zaino.', 'uno', 'Uno before s+consonant or z: uno zaino, uno studente.', 'un', 'una'),
    clue('Ho ___ amico italiano.', 'un', 'Un before a consonant (not s+consonant): un amico.', 'una', 'uno'),
    clue('Come si dice: «I would like an ice cream and a water»?', 'Vorrei un gelato e un’acqua.', 'Gelato takes un; acqua takes un’ (feminine before a vowel).', 'Vorrei una gelato e una acqua.', 'Vorrei uno gelato e un acqua.'),
],
# -are verbs (NO andare; includes studiare, ascoltare, comprare)
[
    clue('Come si dice «We speak»?', 'Noi parliamo', 'Parlare, noi: parliamo. This is the easy “we speak” item, no longer a 500.', 'Voi parlate', 'Loro parlano'),
    clue('Noi ___ la pizza. (mangiare)', 'mangiamo', 'Mangiare, noi: drop -are and add -iamo.', 'mangiate', 'mangiano'),
    clue('Tu ___ la musica. (ascoltare)', 'ascolti', 'Ascoltare is a regular -are verb; tu ascolti, not ascolta.', 'ascolta', 'ascolto'),
    clue('Loro ___ storia. (studiare)', 'studiano', 'Studiare, loro: studiano. (Andare is irregular — it is not in this category.)', 'studiamo', 'studiate'),
    clue('Come si dice a un amico: «I study history on Monday»?', 'Studio storia il lunedì.', 'Tell a friend with the io form: studio. Days of habit take il: il lunedì.', 'Studi storia il lunedì.', 'Studio storia lunedì.'),
],
# Dialogues
[
    clue('Come si dice «How much does it cost?»?', 'Quanto costa?', 'Singular: quanto costa? Plural: quanto costano?', 'Quanto costano?', 'Come costa?'),
    clue('Come si dice «What do you do on the weekend?»?', 'Che cosa fai nel fine settimana?', 'Use the tu form fai and nel fine settimana.', 'Che cosa fa nel fine settimana?', 'Che cosa fai il fine settimana?'),
    clue('Quanto ___ le mele?', 'costano', 'Le mele is plural, so costano, not costa.', 'costa', 'è'),
    clue('Vorrei due chili di ___ . (apples)', 'mele', 'After di you use the noun: due chili di mele.', 'mela', 'mele verdure'),
    clue('Come si dice: «On Saturday I go to the movies with friends»?', 'Sabato vado al cinema con gli amici.', 'Io of andare is vado; al cinema; con gli amici.', 'Sabato vai al cinema con gli amici.', 'Sabato vado il cinema con gli amici.'),
],
# Vocab + life (essere vs avere 500)
[
    clue('Come si dice «the house»?', 'la casa', 'Casa is feminine: la casa.', 'il casa', 'lo casa'),
    clue('Come si dice «How old are you?»?', 'Quanti anni hai?', 'Age uses avere: quanti anni hai?, not sei.', 'Quanti anni sei?', 'Come ti chiami?'),
    clue('Come si dice «I live in New Jersey»?', 'Abito nel New Jersey.', 'Abitare + nel for “in the.” Not essere and not mangiare.', 'Abito in New Jersey.', 'Sono nel New Jersey.'),
    clue('Io ___ quindici anni.', 'ho', 'Age uses avere, not essere: ho quindici anni, not sono quindici anni.', 'sono', 'hai'),
    clue('Come si dice: «We are tired but we have a test»?', 'Siamo stanchi ma abbiamo un test.', 'Tired = essere (siamo stanchi); having a test = avere (abbiamo un test).', 'Abbiamo stanchi ma siamo un test.', 'Siamo stanchi ma siamo un test.'),
],
]

MIDTERM_ALTS = [
# cat 0 articles
[
    [clue('___ quaderno è nuovo.', 'Il', 'Quaderno is masculine: il quaderno.', 'La', 'Lo'),
     clue('___ scuola è grande.', 'La', 'Scuola is feminine: la scuola.', 'Il', 'Lo')],
    [clue('___ isola è bella.', 'L’', 'Isola begins with a vowel: l’isola.', 'La', 'Il'),
     clue('___ università è a Roma.', 'L’', 'Università begins with a vowel: l’università.', 'La', 'Il')],
    [clue('___ zaino è pesante.', 'Lo', 'Zaino begins with z: lo zaino, not il zaino.', 'Il', 'La'),
     clue('Quale articolo va con «zio»?', 'lo', 'Zio begins with z, so lo zio (this is no longer the 500).', 'il', 'l’')],
    [clue('___ studente ascolta la lezione.', 'Lo', 'Studente starts with s+consonant: lo studente, not il studente.', 'Il', 'La'),
     clue('___ zio abita a Roma.', 'Lo', 'Zio takes lo; keep this as practice, not as the top 500.', 'Il', 'L’')],
    [clue('Come si dice: «The student (a boy) is intelligent»?', 'Lo studente è intelligente.', 'Lo studente, not il studente.', 'Il studente è intelligente.', 'La studente è intelligente.'),
     clue('Come si dice: «The students (boys) are in class»?', 'Gli studenti sono in classe.', 'Lo studente → gli studenti, not i studenti.', 'I studenti sono in classe.', 'Le studenti sono in classe.')],
],
# cat 1 plural
[
    [clue('Il plurale di «il ragazzo» è…', 'i ragazzi', 'il → i: i ragazzi.', 'gli ragazzi', 'le ragazze'),
     clue('Il plurale di «la scuola» è…', 'le scuole', 'la → le: le scuole.', 'i scuole', 'gli scuole')],
    [clue('Il plurale di «la ragazza» è…', 'le ragazze', 'la ragazza → le ragazze.', 'i ragazzi', 'gli ragazze'),
     clue('Il plurale di «il giorno» è…', 'i giorni', 'il giorno → i giorni.', 'le giorni', 'gli giorni')],
    [clue('Il plurale di «lo zaino» è…', 'gli zaini', 'lo zaino → gli zaini, not i zaini.', 'i zaini', 'le zaini'),
     clue('Il plurale di «lo studente» è…', 'gli studenti', 'lo studente → gli studenti.', 'i studenti', 'le studenti')],
    [clue('Il plurale di «l’isola» è…', 'le isole', 'l’isola (feminine) → le isole.', 'gli isole', 'i isole'),
     clue('Il plurale di «l’esame» è…', 'gli esami', 'l’esame (masculine) → gli esami.', 'i esami', 'le esami')],
    [clue('Come si dice: «The backpacks are heavy»?', 'Gli zaini sono pesanti.', 'lo zaino → gli zaini sono pesanti, not i zaini.', 'I zaini sono pesanti.', 'Le zaini sono pesanti.'),
     clue('Come si dice: «The friends are Italian»?', 'Gli amici sono italiani.', 'l’amico → gli amici, not i amici.', 'I amici sono italiani.', 'Le amici sono italiani.')],
],
# cat 2 un/una
[
    [clue('C’è ___ ragazzo in classe.', 'un', 'Ragazzo takes un.', 'una', 'uno'),
     clue('C’è ___ ragazza in classe.', 'una', 'Ragazza takes una.', 'un', 'uno')],
    [clue('Ho ___ sorella.', 'una', 'Sorella is feminine: una sorella.', 'un', 'uno'),
     clue('Ho ___ fratello.', 'un', 'Fratello is masculine: un fratello.', 'una', 'uno')],
    [clue('È ___ studente bravo.', 'uno', 'Studente takes uno (s+consonant).', 'un', 'una'),
     clue('Vorrei ___ succo.', 'un', 'Succo takes un.', 'una', 'uno')],
    [clue('Ho ___ amica italiana.', 'un’', 'Amica is feminine before a vowel: un’amica.', 'una', 'un'),
     clue('È ___ isola piccola.', 'un’', 'Isola is feminine before a vowel: un’isola.', 'una', 'uno')],
    [clue('Come si dice: «I would like a backpack»?', 'Vorrei uno zaino.', 'Zaino takes uno, not un or una.', 'Vorrei un zaino.', 'Vorrei una zaino.'),
     clue('Come si dice: «She has a (girl) friend in Italy»?', 'Ha un’amica in Italia.', 'Feminine before a vowel: un’amica, not una amica.', 'Ha una amica in Italia.', 'Ha un amica in Italia.')],
],
# cat 3 verbs
[
    [clue('Io ___ italiano. (parlare)', 'parlo', 'Parlare, io: parlo, not parla.', 'parla', 'parli'),
     clue('Tu ___ italiano. (parlare)', 'parli', 'Parlare, tu: parli, not parla.', 'parla', 'parlo')],
    [clue('Lui ___ la pizza. (mangiare)', 'mangia', 'Mangiare, lui: mangia, not mangio.', 'mangio', 'mangi'),
     clue('Voi ___ la pizza. (mangiare)', 'mangiate', 'Mangiare, voi: mangiate, not mangiamo.', 'mangiamo', 'mangiano')],
    [clue('Noi ___ il pane. (comprare)', 'compriamo', 'Comprare, noi: compriamo.', 'comprate', 'comprano'),
     clue('Voi ___ il pane. (comprare)', 'comprate', 'Comprare, voi: comprate, not compriamo.', 'compriamo', 'comprano')],
    [clue('Io ___ la lezione. (ascoltare)', 'ascolto', 'Ascoltare, io: ascolto.', 'ascolta', 'ascolti'),
     clue('Noi ___ la lezione. (ascoltare)', 'ascoltiamo', 'Ascoltare, noi: ascoltiamo.', 'ascoltate', 'ascoltano')],
    [clue('Come si dice: «We listen to the lesson»?', 'Ascoltiamo la lezione.', 'Noi ascoltiamo, not ascoltate.', 'Ascoltate la lezione.', 'Ascoltiamo il lezione.'),
     clue('Come si dice: «They buy bread at the supermarket»?', 'Comprano il pane al supermercato.', 'Loro comprano; al supermercato (a + il).', 'Compra il pane al supermercato.', 'Comprano il pane il supermercato.')],
],
# cat 4 dialogues
[
    [clue('Come si dice «the cart»?', 'il carrello', 'Carrello = shopping cart.', 'la borsa', 'la cassa'),
     clue('Come si dice «the cash register»?', 'la cassa', 'Cassa = cash register.', 'il carrello', 'lo scaffale')],
    [clue('Come si dice «I go to the movies with friends»?', 'Vado al cinema con gli amici.', 'Vado (io) + al cinema + con gli amici.', 'Vado a scuola con gli amici.', 'Mangio al cinema con gli amici.'),
     clue('Come si dice «I like to go to the park»?', 'Mi piace andare al parco.', 'Mi piace + infinitive andare.', 'Mi piace mangiare al parco.', 'Voglio comprare il parco.')],
    [clue('Scusi, dove ___ le uova?', 'sono', 'Uova is plural: dove sono, not dov’è.', 'è', 'costa'),
     clue('Scusi, quanto ___ il pane?', 'costa', 'Pane is singular: quanto costa?', 'costano', 'sono')],
    [clue('Come si dice «Can I pay by card?»?', 'Posso pagare con la carta?', 'Potere, io: posso + infinitive.', 'Posso comprare una carta?', 'Hai una carta?'),
     clue('Come si dice «Cash or card?»?', 'Contanti o carta?', 'Contanti = cash; carta = card.', 'Pane o formaggio?', 'Qui o là?')],
    [clue('Come si dice: «On Saturday night I eat pizza with friends»?', 'Sabato sera mangio la pizza con gli amici.', 'Io form: mangio, not mangi or mangia.', 'Sabato sera mangi la pizza con gli amici.', 'Sabato sera mangia la pizza con gli amici.'),
     clue('Come si dice: «My friends go downtown»?', 'I miei amici vanno in centro.', 'Andare, loro: vanno (irregular).', 'I miei amici vado in centro.', 'I miei amici andiamo in centro.')],
],
# cat 5 vocab — fix Sono un fratello
[
    [clue('Come si dice «the friend»?', 'l’amico', 'Amico starts with a vowel: l’amico.', 'il fratello', 'l’insegnante'),
     clue('Come si dice «the school»?', 'la scuola', 'Scuola is feminine: la scuola.', 'il scuola', 'lo scuola')],
    [clue('Come si dice «My name is Maria»?', 'Mi chiamo Maria.', 'Chiamarsi, io: mi chiamo.', 'Mi piace Maria.', 'Sono l’amica di Maria.'),
     clue('Come si dice «What’s your name?»?', 'Come ti chiami?', 'Chiamarsi, tu: come ti chiami?', 'Quanti anni hai?', 'Che cosa ti piace?')],
    [clue('Come si dice «I have a brother»?', 'Ho un fratello.', 'Family members you “have” use avere: ho un fratello. A common error is the wrong article (una/il), not “I am a brother.”', 'Ho una fratello.', 'Ho il fratello.'),
     clue('Come si dice «I have a sister»?', 'Ho una sorella.', 'Sorella takes una; use avere, not essere.', 'Ho un sorella.', 'Sono una sorella.')],
    [clue('Mi piace ___ italiano. (to speak)', 'parlare', 'After mi piace use the infinitive: parlare.', 'mangiare', 'studiare'),
     clue('Mi piace ___ al cinema. (to go)', 'andare', 'After mi piace use the infinitive: andare (this verb is irregular in the present, but the infinitive is still andare).', 'mangiare', 'parlare')],
    [clue('Come si dice: «She is Italian and I am hungry»?', 'Lei è italiana e io ho fame.', 'Nationality uses essere (è italiana); hunger uses avere (ho fame).', 'Lei ha italiana e io sono fame.', 'Lei è italiana e io sono fame.'),
     clue('Come si dice: «They are 16 years old»?', 'Hanno sedici anni.', 'Age uses avere: hanno sedici anni, not sono sedici anni.', 'Sono sedici anni.', 'Avete sedici anni.')],
],
]

# New production / contrast clues for all five levels
NEW_BANK = [
# L1 Essere e avere contrast (spiral)
dict(lv='1', cat='Essere e avere', diff=2, q='Io ___ fame. (avere)', a='ho', h='Hunger uses avere: ho fame, never sono fame.', w=['sono', 'hai']),
dict(lv='1', cat='Essere e avere', diff=2, q='Lei ___ italiana. (essere)', a='è', h='Nationality uses essere: lei è italiana, not ha italiana.', w=['ha', 'sono']),
dict(lv='1', cat='Essere e avere', diff=3, q='Noi ___ stanchi. (essere)', a='siamo', h='How you feel uses essere: siamo stanchi, not abbiamo stanchi.', w=['abbiamo', 'siete']),
dict(lv='1', cat='Essere e avere', diff=3, q='Loro ___ sedici anni. (avere)', a='hanno', h='Age uses avere: hanno sedici anni, not sono sedici anni.', w=['sono', 'avete']),
dict(lv='1', cat='Essere e avere', diff=3, q='Come si dice: «I am hungry»?', a='Ho fame.', h='Ho fame (avere), never sono fame.', w=['Sono fame.', 'Ho la fame.']),
dict(lv='1', cat='Essere e avere', diff=3, q='Come si dice: «She is Italian»?', a='È italiana.', h='Lei è italiana (essere). Watch the ending: italiana, not italiano.', w=['Ha italiana.', 'È italiano.']),
dict(lv='1', cat='Essere e avere', diff=4, q='Come si dice: «We are tired»?', a='Siamo stanchi.', h='Noi siamo + plural adjective stanchi.', w=['Abbiamo stanchi.', 'Siamo stanco.']),
dict(lv='1', cat='Essere e avere', diff=5, q='Come si dice: «I am 15 years old and I am hungry»?', a='Ho quindici anni e ho fame.', h='Both age and hunger use avere: ho … anni e ho fame.', w=['Sono quindici anni e sono fame.', 'Ho quindici anni e sono fame.']),
# L1 large-cat production 500s
dict(lv='1', cat='A scuola', diff=5, q='Come si dice: «I have class in the morning»?', a='Ho lezione la mattina.', h='Use avere: ho lezione, and la mattina.', w=['Sono lezione la mattina.', 'Ho lezione il mattina.']),
dict(lv='1', cat='A scuola', diff=5, q='Come si dice: «We do homework after school»?', a='Facciamo i compiti dopo scuola.', h='Noi of fare is facciamo; i compiti = homework.', w=['Fate i compiti dopo scuola.', 'Facciamo il compiti dopo scuola.']),
dict(lv='1', cat='A scuola', diff=5, q='Come si dice: «The teacher explains the lesson»?', a='L’insegnante spiega la lezione.', h='Spiegare, lui/lei: spiega.', w=['L’insegnante spieghiamo la lezione.', 'L’insegnante spiega il lezione.']),
dict(lv='1', cat='A scuola', diff=4, q='Come si dice: «I raise my hand because I have a question»?', a='Alzo la mano perché ho una domanda.', h='Alzare, io: alzo; a question is una domanda, with avere.', w=['Alza la mano perché ho una domanda.', 'Alzo la mano perché sono una domanda.']),
dict(lv='1', cat='A tavola', diff=5, q='Come si dice: «I eat bread with cheese at lunch»?', a='A pranzo mangio il pane con il formaggio.', h='A pranzo; il pane and il formaggio are both masculine.', w=['A pranzo mangio la pane con la formaggio.', 'A cena mangio il pane con il formaggio.']),
dict(lv='1', cat='A tavola', diff=5, q='Come si dice: «I am thirsty; I would like some water»?', a='Ho sete; vorrei dell’acqua.', h='Thirst uses avere: ho sete. Vorrei dell’acqua.', w=['Sono sete; vorrei dell’acqua.', 'Ho sete; vorrei del acqua.']),
dict(lv='1', cat='A tavola', diff=4, q='Come si dice: «We set the table for dinner»?', a='Apparecchiamo la tavola per cena.', h='Apparecchiare, noi: apparecchiamo la tavola.', w=['Apparecchiate la tavola per cena.', 'Apparecchiamo il tavola per cena.']),
dict(lv='1', cat='A tavola', diff=5, q='Come si dice: «Please pass me the salt»?', a='Per favore, passami il sale.', h='Informal tu: passami il sale (sale is masculine).', w=['Per favore, passami la sale.', 'Per favore, passami il sale, lei.']),
dict(lv='1', cat='Famiglia e amici', diff=5, q='Come si dice: «I have a brother and a sister»?', a='Ho un fratello e una sorella.', h='Use avere, and watch the articles: un fratello, una sorella.', w=['Ho il fratello e la sorella.', 'Ho una fratello e un sorella.']),
dict(lv='1', cat='Famiglia e amici', diff=5, q='Come si dice: «My grandparents live in Italy»?', a='I miei nonni abitano in Italia.', h='Nonni is plural; abitare, loro: abitano; in Italia.', w=['I miei nonni abita in Italia.', 'I miei nonni abitano a Italia.']),
dict(lv='1', cat='Famiglia e amici', diff=4, q='Come si dice: «Her best friend is Italian»?', a='La sua migliore amica è italiana.', h='Better friend (girl): la sua migliore amica; essere + italiana.', w=['La sua migliore amica ha italiana.', 'Il suo migliore amica è italiana.']),
dict(lv='1', cat='La scuola in Italia', diff=5, q='Come si dice: «In Italy school starts in September»?', a='In Italia la scuola inizia a settembre.', h='Inizia a settembre (a + month).', w=['In Italia la scuola inizia in settembre.', 'In Italia il scuola inizia a settembre.']),
dict(lv='1', cat='La scuola in Italia', diff=5, q='Come si dice: «Students wear a smock in elementary school»?', a='Alle elementari gli studenti portano il grembiule.', h='Grembiule is the elementary-school smock; gli studenti (plural of lo studente).', w=['Alle elementari i studenti portano il grembiule.', 'Alle elementari gli studenti portano la grembiule.']),
dict(lv='1', cat='La scuola in Italia', diff=4, q='Come si dice: «We have a break in the morning»?', a='Abbiamo la ricreazione la mattina.', h='Ricreazione = recess/break; use avere.', w=['Siamo la ricreazione la mattina.', 'Abbiamo il ricreazione la mattina.']),
dict(lv='1', cat='Geografia', diff=5, q='Come si dice: «Italy is a peninsula in the Mediterranean»?', a='L’Italia è una penisola nel Mediterraneo.', h='L’Italia (article + vowel); una penisola; nel Mediterraneo.', w=['Italia è una penisola nel Mediterraneo.', 'L’Italia è un penisola nel Mediterraneo.']),
# L2 Essere e avere + large cats
dict(lv='2', cat='Essere e avere', diff=2, q='Io ___ fame. (avere)', a='ho', h='Hunger uses avere: ho fame, not sono fame.', w=['sono', 'hai']),
dict(lv='2', cat='Essere e avere', diff=2, q='Lei ___ italiana. (essere)', a='è', h='Nationality uses essere: lei è italiana.', w=['ha', 'sono']),
dict(lv='2', cat='Essere e avere', diff=3, q='Tu ___ americano? (essere)', a='sei', h='Nationality, tu: sei americano?, not hai americano.', w=['hai', 'sono']),
dict(lv='2', cat='Essere e avere', diff=3, q='Voi ___ quindici anni. (avere)', a='avete', h='Age, voi: avete quindici anni, not siete.', w=['siete', 'hanno']),
dict(lv='2', cat='Essere e avere', diff=5, q='Come si dice: «We are tired but we have a test»?', a='Siamo stanchi ma abbiamo un test.', h='Siamo (essere) stanchi, ma abbiamo (avere) un test.', w=['Abbiamo stanchi ma siamo un test.', 'Siamo stanchi ma siamo un test.']),
dict(lv='2', cat='Essere e avere', diff=4, q='Come si dice: «They are 16 years old»?', a='Hanno sedici anni.', h='Age uses avere: hanno sedici anni.', w=['Sono sedici anni.', 'Avete sedici anni.']),
dict(lv='2', cat='Essere e avere', diff=5, q='Come si dice: «You all are tired and you have homework»?', a='Siete stanchi e avete i compiti.', h='Voi: siete stanchi (essere) e avete i compiti (avere).', w=['Avete stanchi e siete i compiti.', 'Siete stanco e avete i compiti.']),
dict(lv='2', cat='Essere e avere', diff=4, q='Come si dice: «I am hungry and I have a test»?', a='Ho fame e ho una verifica.', h='Both use avere: ho fame e ho una verifica (or un test).', w=['Sono fame e sono una verifica.', 'Ho fame e sono una verifica.']),
dict(lv='2', cat='Andare', diff=5, q='Come si dice: «Tomorrow I am going to the movies with friends»?', a='Domani vado al cinema con gli amici.', h='Andare is irregular: io vado; al cinema; con gli amici.', w=['Domani vai al cinema con gli amici.', 'Domani vado il cinema con gli amici.']),
dict(lv='2', cat='Andare', diff=5, q='Come si dice: «They go to the park on Sunday»?', a='Domenica vanno al parco.', h='Andare, loro: vanno (irregular). La domenica / domenica for habit.', w=['Domenica andiamo al parco.', 'Domenica vanno il parco.']),
dict(lv='2', cat='Andare', diff=4, q='Come si dice: «We go to school by bus»?', a='Andiamo a scuola in autobus.', h='Noi andiamo; a scuola; in autobus (not in un autobus).', w=['Andate a scuola in autobus.', 'Andiamo a scuola a autobus.']),
dict(lv='2', cat='Cibo e pasti', diff=5, q='Come si dice: «For breakfast I drink coffee and eat a cornetto»?', a='A colazione bevo il caffè e mangio un cornetto.', h='A colazione; io bevo / mangio; un cornetto.', w=['A colazione bevi il caffè e mangi un cornetto.', 'A pranzo bevo il caffè e mangio un cornetto.']),
dict(lv='2', cat='Cibo e pasti', diff=5, q='Come si dice: «We have dinner at eight»?', a='Ceniamo alle otto.', h='Cenare, noi: ceniamo; alle otto (a + le).', w=['Cenate alle otto.', 'Ceniamo a otto.']),
dict(lv='2', cat='Feste e famiglia', diff=5, q='Come si dice: «On my birthday I eat a cake with my family»?', a='Il giorno del mio compleanno mangio una torta con la mia famiglia.', h='Compleanno; io mangio; una torta; con la mia famiglia.', w=['Il giorno del mio compleanno mangi una torta con la mia famiglia.', 'Il giorno del mio compleanno mangio un torta con la mia famiglia.']),
dict(lv='2', cat='Feste e famiglia', diff=4, q='Come si dice: «At Christmas we open presents»?', a='A Natale apriamo i regali.', h='Aprire, noi: apriamo i regali.', w=['A Natale aprite i regali.', 'A Natale apriamo il regali.']),
dict(lv='2', cat='Il weekend', diff=5, q='Come si dice: «On Saturday I go out with friends»?', a='Sabato esco con gli amici.', h='Uscire is irregular: io esco; con gli amici.', w=['Sabato esci con gli amici.', 'Sabato esco con i amici.']),
dict(lv='2', cat='Il weekend', diff=5, q='Come si dice: «On Sunday I stay home and study»?', a='Domenica resto a casa e studio.', h='Restare, io: resto; a casa; e studio.', w=['Domenica resti a casa e studi.', 'Domenica resto in casa e studia.']),
dict(lv='2', cat='La scuola italiana', diff=5, q='Come si dice: «I have a test tomorrow and I am studying»?', a='Domani ho una verifica e studio.', h='Ho una verifica (avere); e studio (io).', w=['Domani sono una verifica e studio.', 'Domani ho una verifica e studi.']),
dict(lv='2', cat='La scuola italiana', diff=4, q='Come si dice: «The report card comes at the end of the year»?', a='La pagella arriva alla fine dell’anno.', h='Pagella is feminine; arriva alla fine dell’anno.', w=['Il pagella arriva alla fine dell’anno.', 'La pagella arriva alla fine l’anno.']),
dict(lv='2', cat='Verbi -are', diff=5, q='Come si dice: «I study history on Monday»?', a='Studio storia il lunedì.', h='Io studio; days of habit take il: il lunedì. (Andare is irregular and is not a regular -are verb.)', w=['Studi storia il lunedì.', 'Studio storia lunedì.']),
dict(lv='2', cat='Verbi -are', diff=5, q='Come si dice: «We buy bread at the supermarket»?', a='Compriamo il pane al supermercato.', h='Comprare, noi: compriamo; al supermercato (a + il).', w=['Comprate il pane al supermercato.', 'Compriamo il pane il supermercato.']),
dict(lv='2', cat='Verbi -are', diff=5, q='Come si dice: «They listen to music after school»?', a='Ascoltano la musica dopo scuola.', h='Ascoltare, loro: ascoltano; la musica.', w=['Ascoltate la musica dopo scuola.', 'Ascoltano il musica dopo scuola.']),
dict(lv='2', cat='Verbi -are', diff=4, q='Come si dice: «You (tu) speak Italian with your friends»?', a='Parli italiano con i tuoi amici.', h='Parlare, tu: parli, not parla.', w=['Parla italiano con i tuoi amici.', 'Parlo italiano con i tuoi amici.']),
dict(lv='2', cat='Voglio, devo, posso', diff=5, q='Come si dice: «I have to study tonight but I want to go out»?', a='Devo studiare stasera ma voglio uscire.', h='Dovere / volere + infinitive: devo studiare, voglio uscire.', w=['Devo studio stasera ma voglio esco.', 'Devo studiare stasera ma vuoi uscire.']),
# L3
dict(lv='3', cat='Casa dolce casa', diff=5, q='Come si dice: «My room is small but comfortable»?', a='La mia stanza è piccola ma comoda.', h='Stanza is feminine: la mia stanza è piccola ma comoda.', w=['La mia stanza è piccolo ma comodo.', 'Il mio stanza è piccola ma comoda.']),
dict(lv='3', cat='Casa dolce casa', diff=5, q='Come si dice: «We live in an apartment in the city»?', a='Abitiamo in un appartamento in città.', h='Abitare, noi: abitiamo; in un appartamento; in città.', w=['Abitate in un appartamento in città.', 'Abitiamo a un appartamento in città.']),
dict(lv='3', cat='Il futuro', diff=5, q='Come si dice: «Tomorrow I will go to Rome»?', a='Domani andrò a Roma.', h='Futuro of andare, io: andrò; a Roma.', w=['Domani andrà a Roma.', 'Domani andrò in Roma.']),
dict(lv='3', cat='Il futuro', diff=5, q='Come si dice: «We will eat pizza tonight»?', a='Stasera mangeremo la pizza.', h='Futuro of mangiare: mangerò / mangeremo (the i drops).', w=['Stasera mangeremo il pizza.', 'Stasera mangerò la pizza.']),
dict(lv='3', cat='Imperfetto', diff=5, q='Come si dice: «When I was little I played in the park»?', a='Quando ero piccolo, giocavo al parco.', h='Imperfetto for description + habit: ero, giocavo. (piccola if the speaker is feminine.)', w=['Quando sono piccolo, ho giocato al parco.', 'Quando ero piccolo, ho giocavo al parco.']),
dict(lv='3', cat='Imperfetto', diff=5, q='Come si dice: «Every summer we went to the sea»?', a='Ogni estate andavamo al mare.', h='Habit in the past = imperfetto: andavamo, not siamo andati.', w=['Ogni estate siamo andati al mare.', 'Ogni estate andiamo al mare.']),
dict(lv='3', cat='L\'Italia: nord e sud', diff=5, q='Come si dice: «Milan is in the north and Naples is in the south»?', a='Milano è al nord e Napoli è al sud.', h='Al nord / al sud for location in Italy.', w=['Milano è in nord e Napoli è in sud.', 'Milano è al sud e Napoli è al nord.']),
dict(lv='3', cat='L\'Italia: nord e sud', diff=4, q='Come si dice: «In the south people often eat seafood»?', a='Al sud si mangia spesso il pesce.', h='Al sud; si mangia (generic “people eat”).', w=['Al nord si mangia spesso il pesce.', 'Al sud si mangiano spesso il pesce.']),
dict(lv='3', cat='La vita che vorrei', diff=5, q='Come si dice: «I would like to live in Italy next year»?', a='Vorrei vivere in Italia l’anno prossimo.', h='Volere conditional, io: vorrei + infinitive vivere.', w=['Vorrei vivo in Italia l’anno prossimo.', 'Voglio vissuto in Italia l’anno prossimo.']),
dict(lv='3', cat='La vita che vorrei', diff=4, q='Come si dice: «She would like to become a doctor»?', a='Vorrebbe diventare medico.', h='Volere conditional, lei: vorrebbe + infinitive.', w=['Vorrebbe diventa medico.', 'Vorrei diventare medico.']),
dict(lv='3', cat='Passato prossimo', diff=5, q='Come si dice: «Yesterday I went to the movies with my friends»?', a='Ieri sono andato al cinema con i miei amici.', h='Andare takes essere: sono andato (andata if the speaker is feminine).', w=['Ieri ho andato al cinema con i miei amici.', 'Ieri sono andato il cinema con i miei amici.']),
dict(lv='3', cat='Passato prossimo', diff=5, q='Come si dice: «We ate pizza last night»?', a='Ieri sera abbiamo mangiato la pizza.', h='Mangiare takes avere: abbiamo mangiato.', w=['Ieri sera siamo mangiato la pizza.', 'Ieri sera abbiamo mangiato il pizza.']),
dict(lv='3', cat='I tempi', diff=5, q='Come si dice: «Yesterday I ate pizza, but when I was little I ate pasta every day»?', a='Ieri ho mangiato la pizza, ma da piccolo mangiavo la pasta ogni giorno.', h='A finished action: passato prossimo (ho mangiato). A past habit: imperfetto (mangiavo).', w=['Ieri mangiavo la pizza, ma da piccolo ho mangiato la pasta ogni giorno.', 'Ieri ho mangiato la pizza, ma da piccolo ho mangiato la pasta ogni giorno.']),
dict(lv='3', cat='Presente, imperfetto, passato', diff=5, q='Come si dice: «While I was studying, my brother called me»?', a='Mentre studiavo, mio fratello mi ha chiamato.', h='Interrupted action: imperfetto (studiavo); the interruption: passato prossimo (ha chiamato).', w=['Mentre ho studiato, mio fratello mi chiamava.', 'Mentre studiavo, mio fratello mi chiamava ieri una volta.']),
# L4
dict(lv='4', cat='Dante e la lingua', diff=5, q='Come si dice: «Dante wrote the Divine Comedy in Italian, not in Latin»?', a='Dante ha scritto la Divina Commedia in italiano, non in latino.', h='Passato prossimo: ha scritto; titles stay in Italian: la Divina Commedia.', w=['Dante ha scritto la Divina Commedia in latino, non in italiano.', 'Dante è scritto la Divina Commedia in italiano, non in latino.']),
dict(lv='4', cat='Dante e la lingua', diff=4, q='Come si dice: «Italian comes from Latin»?', a='L’italiano deriva dal latino.', h='Derivare da + il = dal latino.', w=['L’italiano deriva al latino.', 'Il italiano deriva dal latino.']),
dict(lv='4', cat='La globalizzazione', diff=5, q='Come si dice: «Many products are made in other countries»?', a='Molti prodotti sono fatti in altri paesi.', h='Essere + past participle: sono fatti; in altri paesi.', w=['Molti prodotti hanno fatti in altri paesi.', 'Molte prodotti sono fatte in altri paesi.']),
dict(lv='4', cat='La globalizzazione', diff=4, q='Come si dice: «We should buy local food»?', a='Dovremmo comprare cibo locale.', h='Dovere conditional, noi: dovremmo + infinitive.', w=['Dovremmo compriamo cibo locale.', 'Dobbiamo comprato cibo locale.']),
dict(lv='4', cat='La tecnologia', diff=5, q='Come si dice: «I use my phone to talk with friends»?', a='Uso il telefono per parlare con gli amici.', h='Usare, io: uso; per + infinitive; con gli amici.', w=['Uso il telefono per parlo con gli amici.', 'Uso il telefono per parlare con i amici.']),
dict(lv='4', cat='La tecnologia', diff=5, q='Come si dice: «Social media can be useful but also a problem»?', a='I social media possono essere utili ma anche un problema.', h='Potere, loro: possono + infinitive essere.', w=['I social media può essere utili ma anche un problema.', 'I social media possono è utili ma anche un problema.']),
dict(lv='4', cat='Storia e arte', diff=5, q='Come si dice: «Michelangelo painted the Sistine Chapel»?', a='Michelangelo ha dipinto la Cappella Sistina.', h='Dipingere, passato prossimo: ha dipinto; la Cappella Sistina.', w=['Michelangelo è dipinto la Cappella Sistina.', 'Michelangelo ha dipinto il Cappella Sistina.']),
dict(lv='4', cat='Storia e arte', diff=4, q='Come si dice: «Rome was the capital of the Roman Empire»?', a='Roma era la capitale dell’Impero romano.', h='Description in the past: imperfetto era; dell’Impero romano.', w=['Roma è stata un giorno la capitale, ieri.', 'Roma era il capitale dell’Impero romano.']),
dict(lv='4', cat='Italiano 4', diff=5, q='Come si dice: «My grandfather lived in the countryside near Bari»?', a='Mio nonno abitava in campagna, vicino a Bari.', h='Habit/description in the past: abitava; vicino a + city.', w=['Mio nonno ha abitato ieri in campagna, vicino a Bari.', 'Mio nonno abitava in campagna, vicino al Bari.']),
dict(lv='4', cat='Italiano 4', diff=5, q='Come si dice: «We went to Rome by train»?', a='Siamo andati a Roma in treno.', h='Andare takes essere: siamo andati; a Roma; in treno.', w=['Abbiamo andato a Roma in treno.', 'Siamo andati a Roma a treno.']),
# AP production 500s
dict(lv='ap', cat='Arte e patrimonio', diff=5, q='Come si dice: «Handmade work costs more but lasts longer»?', a='Il lavoro fatto a mano costa di più ma dura di più.', h='Fatto a mano; costa di più; dura di più.', w=['Il lavoro fatto a mano costano di più ma dura di più.', 'Il lavoro fatto a mano costa di più ma è dura di più.']),
dict(lv='ap', cat='Famiglia e comunità', diff=5, q='Come si dice: «In my community people help each other»?', a='Nella mia comunità la gente si aiuta.', h='Comunità is feminine: la mia comunità; si aiuta (reciprocal).', w=['Nel mio comunità la gente si aiuta.', 'Nella mia comunità la gente aiuta sé stessi ognuno.']),
dict(lv='ap', cat='Lingua e identità', diff=5, q='Come si dice: «Language is an important part of identity»?', a='La lingua è una parte importante dell’identità.', h='Lingua and identità are feminine; dell’identità (di + l’).', w=['Il lingua è una parte importante dell’identità.', 'La lingua è un parte importante dell’identità.']),
dict(lv='ap', cat='Questioni globali', diff=5, q='Come si dice: «We must protect the environment for the future»?', a='Dobbiamo proteggere l’ambiente per il futuro.', h='Dovere, noi: dobbiamo + infinitive proteggere; l’ambiente.', w=['Dobbiamo proteggiamo l’ambiente per il futuro.', 'Dobbiamo proteggere il ambiente per il futuro.']),
dict(lv='ap', cat='Scienza e tecnologia', diff=5, q='Come si dice: «Technology can help students, but we have to use it well»?', a='La tecnologia può aiutare gli studenti, ma dobbiamo usarla bene.', h='Può + infinitive; gli studenti (plural of lo studente); usarla (la tecnologia).', w=['La tecnologia può aiuta i studenti, ma dobbiamo usarla bene.', 'La tecnologia può aiutare i studenti, ma dobbiamo usarla bene.']),
dict(lv='ap', cat='Scuola e salute', diff=5, q='Come si dice: «Students should sleep more and use the phone less»?', a='Gli studenti dovrebbero dormire di più e usare il telefono di meno.', h='Dovere conditional, loro: dovrebbero + infinitive; gli studenti.', w=['Gli studenti dovrebbero dormono di più e usano il telefono di meno.', 'I studenti dovrebbero dormire di più e usare il telefono di meno.']),
dict(lv='ap', cat='Cultura', diff=5, q='Come si dice: «Italian culture is famous in the whole world»?', a='La cultura italiana è famosa in tutto il mondo.', h='Cultura is feminine: è famosa; in tutto il mondo.', w=['La cultura italiana è famoso in tutto il mondo.', 'Il cultura italiana è famosa in tutto il mondo.']),
]

RENAME_CATS = {
    'Verbi: parlare, mangiare, andare': 'Verbi -are: parlare e studiare',
}

# Bank IDs named in the review (update in place so spiral 500s change)
BANK_BY_ID = {
    'c3e54354e98': dict(
        q='Come si dice a un amico: «I study history on Monday»?',
        a='Studio storia il lunedì.',
        h='Tell a friend with the io form: studio. Days of habit take il: il lunedì. Andare is irregular and is not treated as a regular -are verb here.',
        w=['Studi storia il lunedì.', 'Studio storia lunedì.'],
        diff=5,
        cat='Verbi -are: parlare e studiare',
    ),
    'c1938c423d8': dict(
        q='Come si dice: «The students (boys) are in class»?',
        a='Gli studenti sono in classe.',
        h='The plural of lo studente is gli studenti, not i studenti.',
        w=['I studenti sono in classe.', 'Le studenti sono in classe.'],
        diff=5,
        cat='Articoli: il, la, lo, l’',
    ),
}


# Production 500s for remaining small / AP cats that may not come from classic sync
EXTRA_SMALL = [
dict(lv='ap', cat='Geografia', diff=5, q='Come si dice: «Italy is a peninsula in the middle of the Mediterranean»?', a='L’Italia è una penisola in mezzo al Mediterraneo.', h='L’Italia; una penisola; in mezzo al Mediterraneo.', w=['Italia è una penisola in mezzo al Mediterraneo.', 'L’Italia è un penisola in mezzo al Mediterraneo.']),
dict(lv='ap', cat='La casa', diff=5, q='Come si dice: «I live in a small apartment in the center of the city»?', a='Abito in un piccolo appartamento in centro.', h='Abitare, io: abito; in un appartamento; in centro.', w=['Abito a un piccolo appartamento in centro.', 'Abito in un piccola appartamento in centro.']),
dict(lv='ap', cat='La città', diff=5, q='Come si dice: «In the city I go to the museum and then to the café»?', a='In città vado al museo e poi al caffè.', h='Vado al museo (a + il); poi al caffè.', w=['In città vai al museo e poi al caffè.', 'In città vado il museo e poi il caffè.']),
dict(lv='ap', cat='Feste', diff=5, q='Come si dice: «On Christmas Eve we eat fish, and on Christmas we eat meat»?', a='La Vigilia mangiamo il pesce e a Natale mangiamo la carne.', h='La Vigilia is Christmas Eve; many Italian families eat fish that night.', w=['La Vigilia mangiamo la carne e a Natale mangiamo il pesce.', 'La Vigilia mangiamo il pesce e a Natale mangiamo il carne.']),
dict(lv='ap', cat='Verbi', diff=5, q='Come si dice: «If I had more time, I would travel in Italy»?', a='Se avessi più tempo, viaggerei in Italia.', h='Hypothetical: imperfetto congiuntivo (avessi) + condizionale (viaggerei).', w=['Se avevo più tempo, viaggiavo in Italia.', 'Se avessi più tempo, viaggio in Italia.']),
dict(lv='1', cat='Saluti', diff=5, q='Come si dice a un amico: «Hi, my name is Luca and I am happy to meet you»?', a='Ciao, mi chiamo Luca e sono felice di conoscerti.', h='Informal ciao; mi chiamo; essere felice di + infinitive.', w=['Ciao, mi chiamo Luca e ho felice di conoscerti.', 'Buongiorno, si chiama Luca e sono felice di conoscerla.']),
dict(lv='1', cat='Numeri e colori', diff=5, q='Come si dice: «My backpack is blue and I have fifteen books»?', a='Il mio zaino è blu e ho quindici libri.', h='Zaino is masculine: il mio zaino è blu; ho quindici libri (avere).', w=['Il mio zaino è blu e sono quindici libri.', 'La mia zaino è blu e ho quindici libri.']),
dict(lv='2', cat='Tempo libero', diff=5, q='Come si dice: «After school I play soccer with my friends»?', a='Dopo scuola gioco a calcio con i miei amici.', h='Giocare a calcio; io gioco; con i miei amici.', w=['Dopo scuola gioca a calcio con i miei amici.', 'Dopo scuola gioco in calcio con i miei amici.']),
dict(lv='2', cat='Traduzioni', diff=5, q='Come si dice: «Today I am tired, but I have to study»?', a='Oggi sono stanco, ma devo studiare.', h='Sono stanco (essere); devo studiare (dovere + infinitive). Feminine: stanca.', w=['Oggi ho stanco, ma devo studiare.', 'Oggi sono stanco, ma devo studio.']),
]

# Extra old-question rewrites (matched by exact q, optional lv/cat)
BANK_BY_Q = [
    dict(q='Vorrei ___ gelato.', patch=dict(q='Come si dice: «I would like an ice cream and a water»?', a='Vorrei un gelato e un’acqua.', h='Gelato takes un; acqua takes un’ (feminine before a vowel).', w=['Vorrei una gelato e una acqua.', 'Vorrei uno gelato e un acqua.'], diff=5)),
    dict(q='Quale articolo va con «zio»?', patch=dict(q='___ studente è in classe.', a='Lo', h='Use lo before s+consonant: lo studente, not il studente. (lo zio can still appear as easier practice.)', w=['Il', 'La'], diff=4)),
    dict(q='Che cosa significa «Noi parliamo»?', patch=dict(q='Come si dice a un amico: «I study history on Monday»?', a='Studio storia il lunedì.', h='Io form: studio. Days of habit: il lunedì.', w=['Studi storia il lunedì.', 'Studio storia lunedì.'], diff=5)),
    dict(q='Io ___ quindici anni.', patch=dict(diff=3, h='Age uses avere: ho quindici anni, not sono quindici anni.')),
]

SIG_RE = re.compile(r'Che cosa significa\s+«(.+?)»\s*\??', re.I)
WHAT_RE = re.compile(r'What does\s+[«"](.+?)[»"]\s+mean\s*\??', re.I)
SILLY_RE = re.compile(r'^sono un fratello$', re.I)

def snap(c):
    return {'q': c.get('q'), 'a': c.get('a'), 'h': c.get('h'), 'w': list(c.get('w') or []), 'diff': c.get('diff'), 'cat': c.get('cat')}

def apply_clue(dest, src, counts, key):
    before = snap(dest)
    dest['q'] = src['q']
    dest['a'] = src['a']
    dest['h'] = src['h']
    dest['w'] = list(src['w'])
    dest['_touched'] = True
    after = snap(dest)
    changed = before != {**after, 'diff': before['diff'], 'cat': before['cat']} or True
    counts[key] = counts.get(key, 0) + 1
    return before

def production_score(c):
    q = c.get('q') or ''
    a = c.get('a') or ''
    aw = len(a.strip().split())
    ql = q.lower()
    if re.search(r'che cosa significa|what does', ql):
        return 1
    if re.search(r'come si dice a un amico|come si dice:', ql) or ql.startswith('di’ a') or ql.startswith("di' a"):
        return 5 if aw >= 3 else 4
    if aw >= 6:
        return 5
    if aw >= 4:
        return 4
    if aw >= 3:
        return 4 if 'come si dice' in ql else 3
    if '___' in q:
        return 3
    if ' + ' in q:
        return 2
    if ql.startswith('come si dice') and aw <= 2:
        return 2
    return 3

def is_production(c):
    q = (c.get('q') or '')
    a = (c.get('a') or '')
    aw = len(a.strip().split())
    ql = q.lower()
    if re.search(r'che cosa significa|what does', ql):
        return False
    if 'come si dice a un amico' in ql or 'come si dice:' in ql or 'come si dice prima di' in ql:
        return True
    if 'come si dice' in ql and aw >= 3:
        return True
    return aw >= 4

def rebalance_cat(clues):
    """Assign diffs 1-5 so spiral 100→500 climbs; production lands on 500."""
    live = [c for c in clues if not c.get('fin') and not c.get('draft')]
    if len(live) < 2:
        return 0
    changed = 0
    scored = []
    for c in live:
        sc = production_score(c)
        # keep explicit high diffs on new production items
        if c.get('_force_diff'):
            sc = int(c['_force_diff'])
        scored.append((sc, len((c.get('a') or '').split()), c))
    scored.sort(key=lambda x: (x[0], x[1]))
    n = len(scored)
    # Map rank to 1-5, but never bump a recognition item above 2, and
    # never drop a true production item below 4.
    for i, (sc, _aw, c) in enumerate(scored):
        if n >= 5:
            # quartile-ish spread
            rank = int(round(1 + 4 * i / (n - 1)))
        else:
            rank = min(5, max(1, sc))
        if sc <= 1:
            nd = 1 if rank <= 2 else 2
        elif not is_production(c) and sc <= 3 and '___' in (c.get('q') or ''):
            nd = min(3, max(2, rank if rank <= 3 else 3))
        elif is_production(c):
            nd = 5 if sc >= 5 or i >= n - max(1, n // 5) else 4
        else:
            nd = min(4, max(1, min(rank, sc if sc >= 2 else rank)))
        # top production must be 5 if any production exists
        if is_production(c) and i >= n - max(1, min(3, n // 6 or 1)):
            nd = 5
        if c.get('_force_diff'):
            nd = int(c['_force_diff'])
        if c.get('diff') != nd:
            c['diff'] = nd
            c['_touched'] = True
            changed += 1
        else:
            c['diff'] = nd
    return changed

def flip_significa(c):
    q = c.get('q') or ''
    a = c.get('a') or ''
    m = SIG_RE.search(q) or WHAT_RE.search(q)
    if not m:
        return False
    italian = m.group(1).strip()
    english = a.strip()
    # Only flip when the answer is clearly English / a meaning, and Italian is in the question.
    if re.search(r'[àèéìòù]', english) and not re.search(r'\b(the|a|an|to|I|we|you|he|she|they|it is|is )\b', english, re.I):
        return False  # answer already looks Italian
    words = italian.split()
    c['q'] = 'Come si dice «' + english.rstrip('.!?') + '»?'
    c['a'] = italian if italian[0].isupper() or len(words) == 1 else italian
    # If original Italian started with a capital because it was a sentence, keep it.
    c['h'] = c.get('h') or ('Say it in Italian: ' + italian)
    c['_touched'] = True
    c['_flipped'] = True
    return True

def maybe_flip_cat(clues, stats):
    live = [c for c in clues if not c.get('fin') and not c.get('draft')]
    if len(live) < 15:
        return 0
    sig = [c for c in live if SIG_RE.search(c.get('q') or '') or WHAT_RE.search(c.get('q') or '')]
    if len(sig) < 8 and (len(sig) / max(1, len(live))) < 0.25:
        return 0
    flipped = 0
    # Flip sentence-level always; flip every other short item.
    short_i = 0
    for c in sig:
        italian = (SIG_RE.search(c['q']) or WHAT_RE.search(c['q'])).group(1)
        if len(italian.split()) >= 3:
            if flip_significa(c):
                flipped += 1
        else:
            if short_i % 2 == 1:
                if flip_significa(c):
                    flipped += 1
            short_i += 1
    stats['flipped'] += flipped
    return flipped

def replace_silly_w(c, stats):
    w = list(c.get('w') or [])
    nw = []
    changed = False
    for item in w:
        if SILLY_RE.match(str(item or '').strip()):
            # Real-student substitutes: article gender or definite vs indefinite
            if re.search(r'fratello', c.get('a') or '', re.I):
                nw.append('Ho una fratello.')
            else:
                nw.append('Ho una fratello.')
            changed = True
            stats['silly'] += 1
        else:
            nw.append(item)
    if changed:
        c['w'] = nw
        c['_touched'] = True
    return changed


BOARD_LV = {0: '1', 1: '1', 2: '1', 3: '1', 4: '2', 5: '2'}

def sync_classic_to_bank(old_boards, boards, bank, counts, changed_ids):
    """Update the bank copies of classic-board clues so spiral 500s match the new production items."""
    by_q = defaultdict(list)
    for c in bank:
        by_q[c.get('q')].append(c)
    for bi, b in enumerate(boards):
        lv = BOARD_LV[bi]
        for ci, cat in enumerate(b['cats']):
            oldcat = old_boards[bi]['cats'][ci]
            for ri, cl in enumerate(cat['clues']):
                old = oldcat['clues'][ri]
                force = ri + 1
                allowed_cats = {cat['name'], oldcat['name']}
                candidates = []
                for key in (old.get('q'), cl.get('q')):
                    for c in by_q.get(key, []):
                        if c in candidates or c.get('fin'):
                            continue
                        # Never steal a clue from another category or level.
                        if c.get('cat') not in allowed_cats:
                            continue
                        if str(c.get('lv') or lv) != str(lv):
                            continue
                        candidates.append(c)
                chosen = None
                if len(candidates) == 1:
                    chosen = candidates[0]
                elif len(candidates) > 1:
                    for c in candidates:
                        if c.get('q') == old.get('q'):
                            chosen = c
                            break
                    if not chosen:
                        chosen = candidates[0]
                payload = {'q': cl['q'], 'a': cl['a'], 'h': cl['h'], 'w': list(cl.get('w') or []), 'diff': force, 'cat': cat['name']}
                if chosen:
                    # Don't overwrite a different level's copy blindly
                    for k, v in payload.items():
                        chosen[k] = v
                    if not chosen.get('lv'):
                        chosen['lv'] = lv
                    chosen['_touched'] = True
                    chosen['_force_diff'] = force
                    counts['bank_sync'] += 1
                    if chosen.get('id'):
                        changed_ids.append(chosen['id'])
                    # keep index current if q changed
                    if old.get('q') != cl['q']:
                        by_q[cl['q']].append(chosen)
                else:
                    cid = nid(lv, cat['name'], cl['q'], 'classic')
                    rec = {
                        'id': cid, 'lv': lv, 'cat': cat['name'],
                        'q': cl['q'], 'a': cl['a'], 'h': cl['h'], 'w': list(cl.get('w') or []),
                        'src': 'quiz', 'draft': False, 'fin': False, 'diff': force,
                        '_touched': True, '_force_diff': force,
                    }
                    bank.append(rec)
                    by_q[cl['q']].append(rec)
                    counts['bank_sync_new'] += 1
                    changed_ids.append(cid)

def main():
    data = json.loads(EXPORT.read_text())
    boards, alts, bank = data['boards'], data['alts'], data['bank']
    old_boards = copy.deepcopy(boards)
    counts = defaultdict(int)
    examples = []
    changed_ids = []
    shadowed_note = []

    # --- classic mains 500 ---
    for (bi, ci), cl in MAIN_500.items():
        dest = boards[bi]['cats'][ci]['clues'][4]
        before = copy.deepcopy(dest)
        apply_clue(dest, cl, counts, f'classic-500-b{bi}')
        examples.append({'where': f'classic {boards[bi]["name"]} / {boards[bi]["cats"][ci]["name"]} 500', 'before': {'q': before.get('q'), 'a': before.get('a')}, 'after': {'q': dest['q'], 'a': dest['a']}})
        counts['classic_main_500'] += 1

    for (bi, ci, ri), cl in MAIN_OTHER.items():
        dest = boards[bi]['cats'][ci]['clues'][ri]
        apply_clue(dest, cl, counts, f'classic-other-b{bi}')
        counts['classic_main_other'] += 1

    # --- alts 500 boards 0-4 ---
    for (bi, ci), pair in ALTS_500.items():
        for ai, cl in enumerate(pair):
            dest = alts[bi][ci][4][ai]
            apply_clue(dest, cl, counts, f'classic-alt500-b{bi}')
            counts['classic_alt_500'] += 1

    # --- midterm full rebuild ---
    for ci, name in enumerate(MIDTERM_NAMES):
        boards[5]['cats'][ci]['name'] = name
        for ri, cl in enumerate(MIDTERM_MAIN[ci]):
            dest = boards[5]['cats'][ci]['clues'][ri]
            apply_clue(dest, cl, counts, 'midterm_main')
            counts['midterm_main'] += 1
        for ri, pair in enumerate(MIDTERM_ALTS[ci]):
            for ai, cl in enumerate(pair):
                dest = alts[5][ci][ri][ai]
                apply_clue(dest, cl, counts, 'midterm_alt')
                counts['midterm_alt'] += 1
    counts['classic_cat_renames'] = 1

    # --- bank: rename categories ---
    for c in bank:
        if c.get('cat') in RENAME_CATS:
            c['cat'] = RENAME_CATS[c['cat']]
            c['_touched'] = True
            counts['bank_cat_rename'] += 1

    # --- bank by id ---
    by_id = {c.get('id'): c for c in bank if c.get('id')}
    for cid, patch in BANK_BY_ID.items():
        c = by_id.get(cid)
        if not c:
            counts['bank_id_missing'] += 1
            continue
        for k, v in patch.items():
            c[k] = v
        c['_touched'] = True
        c['_force_diff'] = patch.get('diff')
        changed_ids.append(cid)
        counts['bank_by_id'] += 1

    # --- bank by old question (skip already-patched ids) ---
    already = set(BANK_BY_ID)
    for item in BANK_BY_Q:
        for c in bank:
            if c.get('q') == item['q'] and c.get('id') not in already:
                for k, v in item['patch'].items():
                    c[k] = v
                c['_touched'] = True
                if 'diff' in item['patch']:
                    c['_force_diff'] = item['patch']['diff']
                if c.get('id'):
                    changed_ids.append(c['id'])
                    already.add(c['id'])
                counts['bank_by_q'] += 1

    # Sync classic midterm / 500 clues into matching bank records by new question
    # (already handled for named ids). Also sync remaining classic mains to bank
    # when a unique old or new question match exists? We already rewrote those
    # bank copies if they shared the old 500 question. After classic rewrite,
    # try to find bank clues with the NEW classic question and mark them,
    # or add a mirrored quiz clue if missing.
    classic_qs = {}
    for bi, b in enumerate(boards):
        for ci, cat in enumerate(b['cats']):
            for ri, cl in enumerate(cat['clues']):
                classic_qs[cl['q']] = (b['name'], cat['name'], cl)

    # --- silly distractors everywhere in bank ---
    for c in bank:
        replace_silly_w(c, counts)

    # also classic already rewritten; sweep leftovers
    def walk_classic(cl):
        replace_silly_w(cl, counts)
    for b in boards:
        for cat in b['cats']:
            for cl in cat['clues']:
                walk_classic(cl)
    for bc in alts:
        for cc in bc:
            for row in cc:
                for cl in row:
                    walk_classic(cl)

    # --- add new bank clues ---
    existing_q = {(c.get('lv'), c.get('cat'), c.get('q')) for c in bank}
    existing_ids = {c.get('id') for c in bank}
    for raw in (NEW_BANK + EXTRA_SMALL):
        key = (raw['lv'], raw['cat'], raw['q'])
        if key in existing_q:
            # bump existing to our text/diff
            for c in bank:
                if (c.get('lv'), c.get('cat'), c.get('q')) == key:
                    c['a'] = raw['a']; c['h'] = raw['h']; c['w'] = list(raw['w'])
                    c['diff'] = raw['diff']; c['_touched'] = True; c['_force_diff'] = raw['diff']
                    counts['bank_new_merged'] += 1
                    break
            continue
        cid = nid(raw['lv'], raw['cat'], raw['q'])
        if cid in existing_ids:
            cid = nid(raw['lv'], raw['cat'], raw['q'], 'v2')
        rec = {
            'id': cid,
            'lv': raw['lv'],
            'cat': raw['cat'],
            'q': raw['q'],
            'a': raw['a'],
            'h': raw['h'],
            'w': list(raw['w']),
            'src': 'quiz',
            'draft': False,
            'fin': False,
            'diff': raw['diff'],
            '_touched': True,
            '_force_diff': raw['diff'],
        }
        bank.append(rec)
        existing_q.add(key)
        existing_ids.add(cid)
        counts['bank_new'] += 1
        counts[f'bank_new_L{raw["lv"]}'] += 1

    # --- sync classic mains into the bank (so spiral uses the new 500s) ---
    sync_classic_to_bank(old_boards, boards, bank, counts, changed_ids)

    # --- flip recognition-heavy significa in large cats ---
    counts['flipped'] = 0
    by_cat = defaultdict(list)
    for c in bank:
        if not c.get('fin'):
            by_cat[(c.get('lv'), c.get('cat'))].append(c)
    for key, clues in by_cat.items():
        maybe_flip_cat(clues, counts)

    # --- rebalance diffs in every category at every level ---
    for key, clues in by_cat.items():
        nch = rebalance_cat(clues)
        counts['diff_rebalanced_clues'] += nch
        counts['cats_rebalanced'] += 1

    # --- verify production 500 coverage ---
    missing_prod = []
    for (lv, cat), clues in sorted(by_cat.items(), key=lambda x: (str(x[0][0]), x[0][1] or '')):
        live = [c for c in clues if not c.get('draft') and not c.get('fin')]
        if len(live) < 3:
            continue
        top = [c for c in live if (c.get('diff') or 0) >= 5 and is_production(c)]
        if not top:
            missing_prod.append({'lv': lv, 'cat': cat, 'n': len(live), 'maxdiff': max((c.get('diff') or 0) for c in live)})
    counts['cats_missing_prod500'] = len(missing_prod)

    # per-level change counts (touched bank clues)
    per_level = defaultdict(lambda: {'touched': 0, 'new': 0, 'flipped': 0, 'total': 0})
    for c in bank:
        lv = c.get('lv') or '?'
        per_level[lv]['total'] += 1
        if c.get('_touched'):
            per_level[lv]['touched'] += 1
        if c.get('_flipped'):
            per_level[lv]['flipped'] += 1
        if c.get('src') == 'quiz' and c.get('id') and c['id'] not in by_id:
            per_level[lv]['new'] += 1

    # examples from named review items
    def ex_id(cid, label):
        c = by_id.get(cid) or next((x for x in bank if x.get('id') == cid), None)
        if c:
            examples.append({'where': label, 'after': {'q': c['q'], 'a': c['a'], 'id': cid}})

    # keep first 8 diverse examples (already have classic 500s — trim later)
    report = {
        'counts': dict(counts),
        'per_level': {k: dict(v) for k, v in per_level.items()},
        'changed_ids': changed_ids,
        'missing_prod': missing_prod,
        'examples': examples[:12],
        'bank_len': len(bank),
        'classic_boards': len(boards),
    }
    PATCHED.write_text(json.dumps({
        'boards': boards, 'alts': alts, 'bank': bank, 'courses': data['courses']
    }, ensure_ascii=False))
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps({
        'bank_len': len(bank),
        'counts': dict(counts),
        'per_level': {k: dict(v) for k, v in per_level.items()},
        'missing_prod': missing_prod,
        'changed_ids': changed_ids,
    }, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
