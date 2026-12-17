import 'dart:async';
import 'package:flutter/services.dart';
import 'storage_native.dart' if (dart.library.js_interop) 'storage_web.dart' as storage;
import 'package:flutter/material.dart';
import 'repository.dart';
import 'search.dart';
import 'learning_tools.dart';
import 'statistics_screen.dart';

Future<void> main(List<String> args) async {
  WidgetsFlutterBinding.ensureInitialized();
  await storage.initialize();
  if (args.contains('--smoke-test')||storage.browserSmoke) {
    if(storage.browserSmoke)debugPrint('PWA_SMOKE_OPEN');
    final repo=await DictionaryRepository.open().catchError((Object error,StackTrace stack){
      debugPrint('PWA_OPEN_ERROR: '+error.toString()+'\n'+stack.toString());
      throw error;
    });
    try {
      if(storage.browserSmoke)debugPrint('PWA_SMOKE_LOOKUP');
      final results=await repo.search('praefuit');
      if(!results.any((h)=>h.lemma=='praesum'&&h.tier<=1)) throw StateError('Lookup failed');
      final entry=(await repo.search('impero')).firstWhere((h)=>h.tier==0);
      if(!(await repo.locutions(entry.id)).any((n)=>n['latin']=='Dux militibus imperat ut proficiscantur.')) throw StateError('Example missing');
      if(storage.browserSmoke)debugPrint('PWA_SMOKE_PREFS');
      if(storage.expectSavedSmoke&&(await repo.settings())['smoke']!='ok')throw StateError('Preferences did not persist across reload');
      await repo.save('smoke','ok');
      if((await repo.settings())['smoke']!='ok') throw StateError('Preferences failed');
      final g=(await repo.search('gero')).firstWhere((h)=>h.lemma=='gero');
      if(!(await repo.classicalExamples(g.id)).any((e)=>e['author']=='Cesare'))throw StateError('Classical example missing');
      if((await repo.search('familia')).isEmpty)throw StateError('Expanded vocabulary missing');
      final stats=await repo.statistics();
      if(stats['lemmi']!<4503||stats['accezioni']!<5998||stats['analisi']!<106265||stats['autori']!=15)throw StateError('Dictionary statistics mismatch');
      if(stats['accezioni_totali']!=stats['accezioni_con_testo']!+stats['accezioni_senza_testo']!)throw StateError('Coverage partition failed');
      final italian=(await repo.senses(entry.id)).first['text'] as String;
      final term=RegExp(r'[A-Za-zÀ-ž]{3,}').firstMatch(italian)?.group(0);
      if(term==null||!(await repo.search(term,reverse:true,reverseBroad:true)).any((h)=>h.id==entry.id))throw StateError('Reverse lookup failed');
      final backup=await repo.exportProgress();
      await repo.importProgress(backup);
      if((await repo.settings())['smoke']!='ok')throw StateError('Backup roundtrip failed');
      if(await repo.expanded){
        if(stats['analisi_acquisite']!=765540)throw StateError('Extended morphology missing');
        final morph=await repo.search('amabamus');
        if(!morph.any((h)=>h.analyses.any((a)=>a.startsWith('LatInfLexi'))))throw StateError('Extended morphology lookup failed');
      }
      if(await repo.hasQuarantineView){
        final h=(await repo.search('discipulis')).firstWhere((h)=>h.lemma=='discipulus'&&h.tier<=1);
        if(!h.analyses.any((a)=>a.contains('dativo plurale'))||!(await repo.senses(h.id)).isNotEmpty)throw StateError('B146 morphology or gloss missing');
        if((await repo.search('unit synonyms for matching user input',reverse:true,reverseBroad:true)).isNotEmpty)throw StateError('B146 quarantine leak');
        if(storage.browserSmoke)debugPrint('PWA_B146_INTEGRATION_OK');
      }
      if(storage.browserSmoke) debugPrint('PWA_SMOKE_STATS_OK: '+stats.toString());
      if(storage.browserSmoke) debugPrint('PWA_SMOKE_OK');
    } finally {await repo.prefs.close();await repo.db.close();}
    if(storage.browserSmoke)return;
    storage.finishNativeSmoke();
  }
  runApp(const LatinoApp());
}

class LatinoApp extends StatefulWidget {
  const LatinoApp({super.key});
  @override State<LatinoApp> createState()=>_LatinoAppState();
}
class _LatinoAppState extends State<LatinoApp>{
  DictionaryRepository? repo;
  String? failure;
  bool dark=false,focus=false,remember=true;
  double scale=1,spacing=1.5,letters=0;
  String profile='neutral';
  @override void initState(){super.initState();load();}
  Future<void> load() async {
    try{
      final r=await DictionaryRepository.open();
      final p=await r.settings();
      if(!mounted)return;
      setState((){
        repo=r;failure=null;dark=p['dark']=='true';focus=p['focus']=='true';
        remember=p['remember']!='false';
        scale=(double.tryParse(p['scale']??'')??1).clamp(1.0,1.8).toDouble();
        spacing=(double.tryParse(p['spacing']??'')??1.5).clamp(1.2,2.0).toDouble();
        letters=(double.tryParse(p['letters']??'')??0).clamp(0.0,2.0).toDouble();
        profile=p['profile']??'neutral';
      });
    }catch(_){if(mounted)setState(()=>failure='Impossibile aprire il database locale.');}
  }
  Future<void> update(String k,String v) async {
    setState((){
      switch(k){
        case 'dark':dark=v=='true';break;
        case 'focus':focus=v=='true';break;
        case 'remember':remember=v=='true';break;
        case 'scale':scale=double.parse(v);break;
        case 'spacing':spacing=double.parse(v);break;
        case 'letters':letters=double.parse(v);break;
        case 'profile':profile=v;break;
      }
    });
    final r=repo;if(r==null)return;
    await r.save(k,v);
    if(k=='remember'&&!remember){
      await r.save('last_query','');await r.save('last_entry','');
    }
  }
  @override Widget build(BuildContext context){
    ThemeData theme(Brightness b){
      final t=ThemeData(useMaterial3:true,colorScheme:ColorScheme.fromSeed(seedColor:const Color(0xff315c73),brightness:b));
      return t.copyWith(textTheme:t.textTheme.apply(fontSizeFactor:scale));
    }
    return MaterialApp(
      title:'LatinoItaliano',debugShowCheckedModeBanner:false,
      theme:theme(Brightness.light),darkTheme:theme(Brightness.dark),
      themeMode:dark?ThemeMode.dark:ThemeMode.light,
      home:repo==null?Scaffold(body:Center(child:failure==null?const CircularProgressIndicator(semanticsLabel:'Apertura vocabolario locale'):
        Column(mainAxisSize:MainAxisSize.min,children:[Text(failure!),const SizedBox(height:12),FilledButton(onPressed:load,child:const Text('Riprova'))]))):
        DictionaryScreen(repo:repo!,profile:profile,focus:focus,dark:dark,remember:remember,scale:scale,
          spacing:spacing,letters:letters,onSetting:update),
    );
  }
}

class DictionaryScreen extends StatefulWidget{
  final DictionaryRepository repo;
  final String profile;
  final bool focus,dark,remember;
  final double scale,spacing,letters;
  final Future<void> Function(String,String) onSetting;
  const DictionaryScreen({super.key,required this.repo,required this.profile,required this.focus,
    required this.dark,required this.remember,required this.scale,required this.spacing,required this.letters,required this.onSetting});
  @override State<DictionaryScreen> createState()=>_DictionaryScreenState();
}
class _DictionaryScreenState extends State<DictionaryScreen>{
  final controller=TextEditingController();
  final contextController=TextEditingController();
  int contextSerial=0;
  List<Map<String,Object?>> contextHints=[],paradigmForms=[];
  List<SearchHit> hits=[],candidateLinks=[];
  SearchHit? selected;
  List<Map<String,Object?>> senses=[],suggestions=[],formDetails=[],annotations=[],locutions=[],classical=[];
  bool reverse=false,reverseBroad=false,savedOnly=false,saved=false,busy=false,detailBusy=false;
  bool showDetail=false,settingsOpen=false;
  String? error;
  int querySerial=0,detailSerial=0,focusIndex=0;
  Timer? debounce;
  final detailsScroll=ScrollController();
  @override void initState(){super.initState();restore();}
  Future<void> restore() async{
    final p=await widget.repo.settings();
    if(!mounted||controller.text.isNotEmpty||!widget.remember)return;
    controller.text=p['last_query']??'';
    await search();
    if(!mounted)return;
    final id=int.tryParse(p['last_entry']??'');
    for(final h in hits){if(h.id==id){await open(h);break;}}
  }
  @override void didUpdateWidget(covariant DictionaryScreen old){
    super.didUpdateWidget(old);
    if(old.profile!=widget.profile&&selected!=null){refreshSuggestions();}
  }
  Future<void> refreshSuggestions() async {
    final h=selected;if(h==null)return;
    final profile=widget.profile;
    final data=await widget.repo.suggestions(h.id,profile);
    if(mounted&&selected?.id==h.id&&widget.profile==profile)setState(()=>suggestions=data);
  }
  @override void dispose(){debounce?.cancel();controller.dispose();contextController.dispose();detailsScroll.dispose();super.dispose();}
  void changed(String _){debounce?.cancel();querySerial++;debounce=Timer(const Duration(milliseconds:160),search);}
  Future<void> search() async {
    debounce?.cancel();
    final seq=++querySerial;
    final q=controller.text;
    final rev=reverse;final only=savedOnly;final broad=reverseBroad;
    setState((){busy=true;error=null;});
    try{
      final result=await widget.repo.search(q,reverse:rev,savedOnly:only,reverseBroad:broad);
      if(!mounted||seq!=querySerial)return;
      setState((){hits=result;busy=false;});
      if(widget.remember&&!only)await widget.repo.save('last_query',q);
    }catch(_){if(mounted&&seq==querySerial)setState((){error='Ricerca non riuscita. Riprova.';busy=false;});}
  }
  Future<void> open(SearchHit h) async{
    final seq=++detailSerial;
    ++contextSerial;contextController.clear();
    setState((){selected=h;showDetail=true;candidateLinks=[];senses=[];suggestions=[];formDetails=[];annotations=[];locutions=[];classical=[];contextHints=[];paradigmForms=[];focusIndex=0;detailBusy=true;saved=false;error=null;});
    try{
      final data=await widget.repo.senses(h.id);
      final notes=await widget.repo.annotations(h.id);
      final forms=await widget.repo.allForms(h.id);
      final phrases=await widget.repo.locutions(h.id);
      final examples=await widget.repo.classicalExamples(h.id);
      final grammar=await widget.repo.formDetails(h.id,controller.text);
      final links=await widget.repo.candidateEntries(h.id);
      final isSaved=await widget.repo.isSaved(h.id);
      if(!mounted||seq!=detailSerial)return;
      setState((){senses=data;candidateLinks=links;paradigmForms=forms;annotations=notes;locutions=phrases;classical=examples;formDetails=grammar;saved=isSaved;detailBusy=false;});
      await refreshSuggestions();
      if(widget.remember)await widget.repo.save('last_entry',h.id.toString());
    }catch(_){if(mounted&&seq==detailSerial)setState((){detailBusy=false;error='Voce non disponibile.';});}
  }
  Future<void> updateContext(String value) async {
    final h=selected;if(h==null)return;
    final seq=++contextSerial;
    final rows=await widget.repo.contextSuggestions(h.id,value);
    if(mounted&&seq==contextSerial&&selected?.id==h.id)setState(()=>contextHints=rows);
  }
  Future<void> toggle() async{
    final h=selected;if(h==null)return;
    await widget.repo.toggleSaved(h.id);
    final s=await widget.repo.isSaved(h.id);
    if(mounted&&selected?.id==h.id)setState(()=>saved=s);
    if(savedOnly&&mounted)await search();
  }
  static const tracks={'scientifico':'Liceo scientifico','classico':'Liceo classico','scienze_umane':'Liceo scienze umane'};
  List<DropdownMenuItem<String>> profiles()=>[
    const DropdownMenuItem(value:'neutral',child:Text('Nessuna personalizzazione')),
    for(final track in tracks.entries)for(var y=1;y<=5;y++)
      DropdownMenuItem(value:track.key+'-'+y.toString(),child:Text(track.value+' – '+y.toString()+'ª')),
  ];
  Future<void> progressBackup() async {
    final controller=TextEditingController();
    try{
      controller.text=await widget.repo.exportProgress();
      if(!mounted)return;
      await showDialog<void>(context:context,builder:(ctx)=>AlertDialog(
        title:const Text('Backup e ripristino'),
        content:SizedBox(width:460,child:Column(mainAxisSize:MainAxisSize.min,children:[
          const Text('Copia il backup in un file personale. Per ripristinarlo, incolla qui il testo di un backup della stessa versione del vocabolario. Il ripristino unisce i dati.'),
          const SizedBox(height:12),
          TextField(controller:controller,maxLines:5,decoration:const InputDecoration(border:OutlineInputBorder(),labelText:'Backup JSON')),
        ])),
        actions:[
          TextButton(onPressed:()async{await Clipboard.setData(ClipboardData(text:controller.text));if(mounted)ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content:Text('Backup copiato')));},child:const Text('Copia')),
          TextButton(onPressed:()async{
            try{await widget.repo.importProgress(controller.text);if(ctx.mounted)Navigator.pop(ctx);if(mounted)ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content:Text('Backup importato. Riapri l’app per aggiornare le impostazioni.')));}
            catch(_){if(mounted)ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content:Text('Backup non valido o incompatibile.')));}
          },child:const Text('Ripristina')),
          TextButton(onPressed:()=>Navigator.pop(ctx),child:const Text('Chiudi'))
        ]));
    }finally{controller.dispose();}
  }
  Widget settings(){
    return Padding(padding:const EdgeInsets.fromLTRB(12,0,12,8),child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      const Text('Personalizzazione',style:TextStyle(fontWeight:FontWeight.bold)),
      OutlinedButton.icon(onPressed:progressBackup,icon:const Icon(Icons.backup),label:const Text('Backup e ripristino')),
      DropdownButtonFormField<String>(isExpanded:true,value:profiles().any((p)=>p.value==widget.profile)?widget.profile:'neutral',
        decoration:const InputDecoration(labelText:'Percorso scolastico (facoltativo)'),
        items:profiles(),onChanged:(v){if(v!=null)widget.onSetting('profile',v);}),
      const Text('Priorità didattiche dimostrative solo per 2ª scientifico e 4ª classico. Tutte le voci restano disponibili.'),
      SwitchListTile(contentPadding:EdgeInsets.zero,title:const Text('Sfondo scuro'),value:widget.dark,onChanged:(v)=>widget.onSetting('dark',v.toString())),
      SwitchListTile(contentPadding:EdgeInsets.zero,title:const Text('Una accezione per volta'),value:widget.focus,onChanged:(v)=>widget.onSetting('focus',v.toString())),
      SwitchListTile(contentPadding:EdgeInsets.zero,title:const Text('Ricorda ultima ricerca e voce'),value:widget.remember,onChanged:(v)=>widget.onSetting('remember',v.toString())),
      const Text('Dimensione del testo'),
      Slider(value:widget.scale,min:1,max:1.8,divisions:8,label:widget.scale.toStringAsFixed(1),semanticFormatterCallback:(v)=>v.toStringAsFixed(1),onChanged:(v)=>widget.onSetting('scale',v.toString())),
      const Text('Interlinea'),
      Slider(value:widget.spacing,min:1.2,max:2,divisions:8,label:widget.spacing.toStringAsFixed(1),onChanged:(v)=>widget.onSetting('spacing',v.toString())),
      const Text('Spaziatura lettere'),
      Slider(value:widget.letters,min:0,max:2,divisions:8,label:widget.letters.toStringAsFixed(1),onChanged:(v)=>widget.onSetting('letters',v.toString())),
    ]));
  }
  Widget lookup(){
    return Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      Padding(padding:const EdgeInsets.all(12),child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
        TextField(controller:controller,decoration:InputDecoration(labelText:reverse?'Cerca in italiano':'Cerca una parola latina',
          border:const OutlineInputBorder(),prefixIcon:const Icon(Icons.search),
          suffixIcon:IconButton(tooltip:'Cancella ricerca',onPressed:(){controller.clear();search();},icon:const Icon(Icons.clear))),
          textInputAction:TextInputAction.search,onSubmitted:(_)=>search(),onChanged:changed),
        const SizedBox(height:8),
        Wrap(spacing:8,runSpacing:4,children:[
          ChoiceChip(label:const Text('Latino–italiano'),selected:!reverse&&!savedOnly,onSelected:(_){setState((){reverse=false;savedOnly=false;});search();}),
          ChoiceChip(label:const Text('Italiano–latino'),selected:reverse&&!savedOnly,onSelected:(_){setState((){reverse=true;savedOnly=false;});search();}),
          ChoiceChip(label:const Text('Salvati'),selected:savedOnly,onSelected:(_){setState(()=>savedOnly=true);search();}),
        ]),
      ])),
      if(reverse&&!savedOnly)SwitchListTile(dense:true,title:const Text('Includi riferimenti nel testo'),subtitle:const Text('Mostra anche occorrenze non equivalenti a una traduzione diretta'),value:reverseBroad,onChanged:(v){setState(()=>reverseBroad=v);search();}),
      if(busy)const LinearProgressIndicator(semanticsLabel:'Ricerca in corso'),
      if(error!=null)Padding(padding:const EdgeInsets.all(12),child:Text(error!)),
      if(!busy&&hits.isEmpty)Padding(padding:const EdgeInsets.all(16),child:Text(controller.text.isEmpty&&!savedOnly?'Prova: puellarum, rosae, vis, tulit, cum o puela.':'Nessun risultato nel vocabolario installato.')),
      Expanded(child:ListView.builder(itemCount:hits.length,itemBuilder:(context,i){
        final h=hits[i];final label=savedOnly?'Salvato':reverse?(h.tier==0?'Traduzione esatta':h.tier==1?'Traduzione vicina':'Riferimento nel testo'):h.segmented?'Possibile enclitica':const ['Lemma esatto','Forma riconosciuta','Inizia con','Possibile refuso'][h.tier];
        return ListTile(selected:selected?.id==h.id,title:Text(h.lemma,style:const TextStyle(fontWeight:FontWeight.w600)),
          subtitle:Text(h.pos+' · '+h.paradigm+'\n'+label+(h.analyses.isEmpty?'':reverse&&!savedOnly?' · '+h.analyses.first:' · '+h.analyses.length.toString()+' analisi')),
          isThreeLine:true,onTap:()=>open(h));
      }))
    ]);
  }
  Widget detail(){
    final h=selected;if(h==null)return const Center(child:Padding(padding:EdgeInsets.all(24),child:Text('Seleziona una voce per consultare i significati.')));
    final reading=TextStyle(height:widget.spacing,letterSpacing:widget.letters);
    final all=senses;
    final visible=widget.focus&&all.isNotEmpty?[all[focusIndex.clamp(0,all.length-1).toInt()]]:all;
    return SelectionArea(child:ListView(controller:detailsScroll,key:ValueKey(h.id),padding:const EdgeInsets.all(20),children:[
      Row(crossAxisAlignment:CrossAxisAlignment.start,children:[
        Expanded(child:Semantics(header:true,child:Text(h.lemma,style:Theme.of(context).textTheme.headlineLarge?.copyWith(fontWeight:FontWeight.bold)))),
        IconButton(tooltip:saved?'Rimuovi dai salvati':'Salva per il ripasso',onPressed:toggle,icon:Icon(saved?Icons.bookmark:Icons.bookmark_border))
      ]),
      Text(h.paradigm,style:reading),Text(h.pos,style:reading),
      const SizedBox(height:12),
      if(h.analyses.isNotEmpty)...[
        Semantics(header:true,child:const Text('Analisi possibili',style:TextStyle(fontWeight:FontWeight.bold))),
        for(final a in h.analyses)Padding(padding:const EdgeInsets.symmetric(vertical:6),child:Text(a,style:reading)),
        for(final g in formDetails)if(g['explanation_it']!=null)ExpansionTile(title:Text('Come riconoscerla: '+(g['label_it'] as String)),children:[Padding(padding:const EdgeInsets.all(12),child:Text(g['explanation_it'] as String,style:reading))]),
        const Divider(),
      ],
      if(paradigmForms.isNotEmpty)ExpansionTile(title:Text('Forme disponibili (bozza) · ${paradigmForms.length} analisi'),children:[
        for(final f in paradigmForms)ListTile(dense:true,contentPadding:EdgeInsets.zero,title:Text(f['surface'] as String),subtitle:Text(f['analysis_it'] as String)),
      ]),
      if(candidateLinks.isNotEmpty)...[
        const Text('Voci del vocabolario associate per grafia (da verificare)',style:TextStyle(fontWeight:FontWeight.bold)),
        for(final link in candidateLinks)ListTile(contentPadding:EdgeInsets.zero,title:Text(link.lemma),subtitle:Text(link.pos),trailing:const Icon(Icons.chevron_right),onTap:()=>open(link)),
      ],
      if(!detailBusy&&senses.isEmpty)const Text('Nessuna definizione italiana disponibile per questa identità. Le eventuali voci collegate sono candidate, non equivalenze certe.'),
      if(detailBusy)const LinearProgressIndicator(semanticsLabel:'Caricamento voce'),
      if(suggestions.isNotEmpty)...[
        Semantics(header:true,child:const Text('Suggerimenti per il tuo percorso (bozza)',style:TextStyle(fontWeight:FontWeight.bold))),
        for(final s in suggestions)Card(child:Padding(padding:const EdgeInsets.all(12),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
          Text((s['sort_order']).toString()+'. '+(s['text'] as String),style:reading.copyWith(fontWeight:FontWeight.w600)),
          Text(s['label_it'] as String,style:reading),
          Text(s['explanation_it'] as String,style:reading),
        ]))),
      ],
      Row(children:[
        Expanded(child:Semantics(header:true,child:Text('Accezioni disponibili',style:Theme.of(context).textTheme.titleLarge))),
      ]),
      SwitchListTile(contentPadding:EdgeInsets.zero,title:const Text('Una accezione per volta'),value:widget.focus,onChanged:(v)=>widget.onSetting('focus',v.toString())),
      for(final s in visible)Padding(padding:const EdgeInsets.symmetric(vertical:10),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
        Text(s['sort_order'].toString()+'. '+(s['text'] as String),style:reading.copyWith(fontWeight:FontWeight.w600)),
        if(s['latin_text']!=null)...[
          const SizedBox(height:6),const Text('Esempio didattico'),
          Text(s['latin_text'] as String,style:reading),const Text('Italiano'),Text(s['italian_text'] as String,style:reading)
        ],
        const Divider(),
      ])),
      if(widget.focus&&all.isNotEmpty)Wrap(spacing:12,runSpacing:8,crossAxisAlignment:WrapCrossAlignment.center,children:[
        OutlinedButton(onPressed:focusIndex>0?()=>setState(()=>focusIndex--):null,child:const Text('Precedente')),
        Text((focusIndex+1).toString()+' di '+all.length.toString()),
        OutlinedButton(onPressed:focusIndex<all.length-1?()=>setState(()=>focusIndex++):null,child:const Text('Successiva')),
      ]),
      ExpansionTile(title:const Text('Contesto facoltativo (sperimentale)'),children:[
        TextField(controller:contextController,onChanged:updateContext,decoration:const InputDecoration(labelText:'Parole latine del contesto')),
        const Text('Indizi lessicali, non traduzione automatica. Tutte le accezioni restano disponibili.'),
        for(final hint in contextHints)ListTile(contentPadding:EdgeInsets.zero,title:Text(hint['text'] as String)),
      ]),
      if(annotations.isNotEmpty)...[
        const Text('Note redazionali (bozza)',style:TextStyle(fontWeight:FontWeight.bold)),
        for(final n in annotations)Text('${n['sort_order']}. ${n['note']}',style:reading),
      ],
      if(classical.isNotEmpty)...[
        const Text('Esempi d’autore (traduzioni e associazioni in bozza)',style:TextStyle(fontWeight:FontWeight.bold)),
        for(final e in classical)if(visible.any((s)=>s['sort_order']==e['sort_order']))
          Card(child:Padding(padding:const EdgeInsets.all(12),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
            Text(e['latin'] as String,style:reading.copyWith(fontStyle:FontStyle.italic)),
            Text(e['italian'] as String,style:reading),
            Text(e['author'].toString()+', '+e['work'].toString()+', '+e['locus'].toString()+' · accezione '+e['sort_order'].toString(),style:Theme.of(context).textTheme.bodySmall),
          ]))),
      ],
      if(locutions.isNotEmpty)...[
        const Text('Locuzioni (bozza)',style:TextStyle(fontWeight:FontWeight.bold)),
        for(final l in locutions)ListTile(contentPadding:EdgeInsets.zero,title:Text(l['latin'] as String),subtitle:Text(l['italian'] as String)),
      ],
      const SizedBox(height:16),const Text('Contenuti dimostrativi non validati: non utilizzare come vocabolario definitivo.'),
    ]));
  }
  @override Widget build(BuildContext context){
    return Scaffold(appBar:AppBar(title:const Text('LatinoItaliano'),actions:[
      IconButton(tooltip:'Statistiche del vocabolario',onPressed:()=>Navigator.of(context).push(MaterialPageRoute(builder:(_)=>StatisticsScreen(load:widget.repo.statistics,info:widget.repo.dictionaryInfo))),icon:const Icon(Icons.bar_chart)),
      IconButton(tooltip:'Schede di grammatica',onPressed:()=>Navigator.of(context).push(MaterialPageRoute(builder:(_)=>GrammarScreen(repo:widget.repo))),icon:const Icon(Icons.menu_book)),
      IconButton(tooltip:'Ripasso facoltativo',onPressed:()=>Navigator.of(context).push(MaterialPageRoute(builder:(_)=>ReviewScreen(repo:widget.repo))),icon:const Icon(Icons.style)),
      IconButton(tooltip:'Impostazioni di lettura e profilo',onPressed:()=>setState(()=>settingsOpen=!settingsOpen),icon:const Icon(Icons.tune)),
    ]),body:SafeArea(child:LayoutBuilder(builder:(context,c){
      final wide=c.maxWidth>=850;
      return Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
        Material(color:Theme.of(context).colorScheme.secondaryContainer,child:const Padding(padding:EdgeInsets.all(8),child:Text('Vocabolario offline · contenuti in revisione'))),
        if(settingsOpen)Flexible(flex:2,child:SingleChildScrollView(child:settings())),
        if(!wide&&showDetail)Align(alignment:Alignment.centerLeft,child:TextButton.icon(onPressed:()=>setState(()=>showDetail=false),icon:const Icon(Icons.arrow_back),label:const Text('Torna alla ricerca'))),
        Expanded(flex:3,child:wide?Row(children:[
          SizedBox(width:(c.maxWidth*0.36).clamp(290,430).toDouble(),child:lookup()),
          const VerticalDivider(width:1),
          Expanded(child:detail())
        ]):showDetail?detail():lookup()),
      ]);
    })));
  }
}
