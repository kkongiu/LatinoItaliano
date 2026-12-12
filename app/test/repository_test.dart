import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:latino_italiano/repository.dart';

void main(){
  late Database dictionary;
  late Database prefs;
  late DictionaryRepository repo;
  setUpAll(() async {
    sqfliteFfiInit();
    dictionary=await databaseFactoryFfi.openDatabase(File('assets/learning-demo.sqlite').absolute.path,options:OpenDatabaseOptions(readOnly:true));
  });
  setUp(() async {
    prefs=await databaseFactoryFfi.openDatabase(inMemoryDatabasePath);
    await prefs.execute('CREATE TABLE pref(k TEXT PRIMARY KEY, v TEXT NOT NULL)');
    await prefs.execute('CREATE TABLE bookmark(entry_id INTEGER PRIMARY KEY)');
    await DictionaryRepository.createReviewTable(prefs);
    repo=DictionaryRepository(dictionary,prefs);
  });
  tearDown(() async {await prefs.close();});
  tearDownAll(() async {await dictionary.close();});
  test('biennio: frequent pronouns and sum forms retain alternatives',() async{
    for(final item in {'cuius':'qui','eius':'is','id':'is','esset':'sum','esse':'sum','amaret':'amo'}.entries){
      expect((await repo.search(item.key)).any((h)=>h.lemma==item.value&&h.tier<=1),isTrue);
    }
    final h=(await repo.search('cuius')).where((h)=>h.lemma=='qui'&&h.tier==1);
    expect(h.length,2);
  });
  test('statistics count installed dictionary and distinguish forms from analyses',() async{
    final stats=await repo.statistics();
    expect(stats['lemmi'],greaterThanOrEqualTo(4503));
    expect(stats['voci'],greaterThanOrEqualTo(stats['lemmi']!));
    expect(stats['accezioni'],greaterThanOrEqualTo(5998));
    expect(stats['analisi'],greaterThanOrEqualTo(106265));
    expect(stats['forme'],lessThanOrEqualTo(stats['analisi']!));
    expect(stats['autori'],15);
    expect(stats['locuzioni'],greaterThan(0));
    expect(stats['grammatica'],greaterThan(0));
    expect(stats['lemmi'],(await dictionary.rawQuery('SELECT count(DISTINCT search_key) AS n FROM entry')).single['n']);
  });
  test('B067 author excerpts associated with the relevant sense',() async{
    final h=(await repo.search('gero')).firstWhere((h)=>h.lemma=='gero');
    final e=await repo.classicalExamples(h.id);
    expect(e.any((x)=>x['author']=='Cesare'&&x['locus']=='1.1.4'&&x['sort_order']==2),isTrue);
  });
  test('B062 original lemma and paradigm additions',() async{
    for(final item in {'gessit':'gero','defecerat':'deficio','adepti':'adipiscor','patriam':'patria','tyranni':'tyrannus','ducem':'dux'}.entries){
      expect((await repo.search(item.key)).any((h)=>h.lemma==item.value&&h.tier<=1),isTrue);
    }
  });
  test('B052 notes are linked to the correct sense and examples are labelled',() async{
    final h=(await repo.search('praefuit')).firstWhere((h)=>h.lemma=='praesum'&&h.tier==1);
    final notes=await repo.locutions(h.id);
    expect(notes.any((n)=>n['latin']=='Exercitui praefuit.'&&n['note'].toString().contains('da validare')),isTrue);
    final impero=(await repo.search('impero')).firstWhere((h)=>h.lemma=='impero'&&h.tier==0);
    expect((await repo.locutions(impero.id)).any((n)=>n['latin']=='Dux militibus imperat ut proficiscantur.'),isTrue);
  });
  test('B043 vocabulary and explicitly labelled enclitic suggestions',() async{
    expect((await repo.search('Miltiadem')).any((h)=>h.lemma=='Miltiades'&&h.tier==1&&!h.segmented),isTrue);
    expect((await repo.search('idque')).any((h)=>h.lemma=='is'&&h.segmented),isTrue);
    expect((await repo.search('namque')).any((h)=>h.lemma=='namque'&&h.tier==0&&!h.segmented),isTrue);
    expect((await repo.search('namque')).any((h)=>h.segmented),isFalse);
    expect((await repo.search('feceramus')).any((h)=>h.lemma=='facio'&&h.tier==1&&!h.segmented),isTrue);
    expect((await repo.search('civium')).any((h)=>h.lemma=='civis'&&h.tier==1),isTrue);
  });
  test('expanded morphology and paradigm listing',() async{
    for(final item in {'aquarum':'aqua','ferunt':'fero','potuerunt':'possum','capiunt':'capio'}.entries){
      expect((await repo.search(item.key)).any((h)=>h.lemma==item.value&&h.tier<=1),isTrue);
    }
    final h=(await repo.search('fero')).firstWhere((h)=>h.tier==0);
    expect((await repo.allForms(h.id)).any((f)=>f['surface']=='ferunt'),isTrue);
  });
  test('expanded original demo and three morphology fixes',() async{
    expect((await dictionary.rawQuery('SELECT count(DISTINCT search_key) AS n FROM entry')).first['n'],greaterThanOrEqualTo(4503));
    for(final item in {'partes':'pars','fortissimi':'fortis','portu':'portus'}.entries){
      expect((await repo.search(item.key)).any((h)=>h.lemma==item.value&&h.tier<=1),isTrue);
    }
    final h=(await repo.search('os')).firstWhere((h)=>h.tier==0&&h.paradigm.contains('oris'));
    expect(await repo.annotations(h.id),isNotEmpty);
    expect(await repo.contextSuggestions(h.id,'os aperire'),isNotEmpty);
    expect(await repo.contextSuggestions(h.id,'ignotum'),isEmpty);
    expect(await repo.senses(h.id),isNotEmpty);
  });
  test('actual database: all four analyses of rosae survive',() async{
    final hits=await repo.search('rosae');
    expect(hits.first.lemma,'rosa');
    expect(hits.first.tier,1);
    expect(hits.first.analyses.toSet(),{'Genitivo singolare','Dativo singolare','Nominativo plurale','Vocativo plurale'});
  });
  test('actual database: exact lemma and form alternative both survive',() async{
    final hits=await repo.search('vis');
    expect(hits.first.lemma,'vis');
    expect(hits.first.tier,0);
    expect(hits.any((h)=>h.lemma=='volo'&&h.tier==1),isTrue);
  });
  test('actual database: distinct homonyms and traditional spelling',() async{
    final hits=await repo.search('jus');
    expect(hits.where((h)=>h.tier==0&&h.lemma=='ius').length,2);
  });
  test('actual database: typo suggestion is not exact match',() async{
    final hits=await repo.search('puela');
    expect(hits.any((h)=>h.lemma=='puella'&&h.tier==3),isTrue);
  });
  test('actual database: profiles do not remove canonical senses',() async{
    final hits=await repo.search('cum');
    final h=hits.singleWhere((h)=>h.tier==0&&h.pos=='congiunzione');
    final all=await repo.senses(h.id);
    expect(all.length,4);
    expect(await repo.suggestions(h.id,'neutral'),isEmpty);
    final sc=await repo.suggestions(h.id,'scientifico-2');
    final cl=await repo.suggestions(h.id,'classico-4');
    expect(sc.first['label_it'],'Subordinata temporale');
    expect(cl.first['label_it'],'Subordinata causale');
    expect(await repo.senses(h.id),all);
  });
  test('actual database: reverse search and literal wildcards',() async{
    expect((await repo.search('ragazza',reverse:true)).any((h)=>h.lemma=='puella'),isTrue);
    expect(await repo.search('%',reverse:true),isEmpty);
  });
  test('actual database: local bookmark and preference operations',() async{
    final h=(await repo.search('puella')).first;
    expect(await repo.isSaved(h.id),isFalse);
    await repo.toggleSaved(h.id);
    expect((await repo.search('',savedOnly:true)).single.id,h.id);
    await repo.save('profile','scientifico-2');
    expect((await repo.settings())['profile'],'scientifico-2');
    await repo.toggleSaved(h.id);
    expect(await repo.search('',savedOnly:true),isEmpty);
  });
  test('review is local, optional and preserves saved word',() async{
    final h=(await repo.search('rosa')).first;
    await repo.toggleSaved(h.id);
    const now=1000000;
    expect((await repo.dueBookmarks(now)).single.id,h.id);
    await repo.grade(h.id,false,now);
    expect(await repo.dueBookmarks(now),isEmpty);
    expect((await repo.dueBookmarks(now+600000)).single.id,h.id);
    await repo.grade(h.id,true,now+600000);
    expect(await repo.dueBookmarks(now+600000),isEmpty);
    expect(await repo.isSaved(h.id),isTrue);
  });
  test('grammar explanations retain all ambiguous analyses',() async{
    final h=(await repo.search('rosae')).first;
    final g=await repo.formDetails(h.id,'rosae');
    expect(g.length,4);
    expect(g.every((x)=>x['explanation_it']!=null),isTrue);
  });
}
