import 'package:flutter_test/flutter_test.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:latino_italiano/repository.dart';

void main(){
  late Database dictionary;
  late Database prefs;
  late DictionaryRepository repo;
  setUpAll(() async {
    sqfliteFfiInit();
    dictionary=await databaseFactoryFfi.openDatabase('assets/learning-demo.sqlite',options:OpenDatabaseOptions(readOnly:true));
  });
  setUp(() async {
    prefs=await databaseFactoryFfi.openDatabase(inMemoryDatabasePath);
    await prefs.execute('CREATE TABLE pref(k TEXT PRIMARY KEY, v TEXT NOT NULL)');
    await prefs.execute('CREATE TABLE bookmark(entry_id INTEGER PRIMARY KEY)');
    repo=DictionaryRepository(dictionary,prefs);
  });
  tearDown(() async {await prefs.close();});
  tearDownAll(() async {await dictionary.close();});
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
}
