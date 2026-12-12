import 'dart:convert';
import 'dart:js_interop';
import 'package:flutter/services.dart';
import 'package:flutter/foundation.dart' show debugPrint;
import 'package:sqflite/sqflite.dart' as sqflite;
import 'package:sqflite_common_ffi_web/sqflite_ffi_web.dart';
import 'package:web/web.dart' as browser;

@JS('latinoWasmUri')
external JSString get _wasmUri;

const _prefKey='latinoitaliano.prefs.v1';
late final sqflite.DatabaseFactory _factory;
Future<void> initialize() async {
  _factory=createDatabaseFactoryFfiWeb(
    noWebWorker:true,
    options:SqfliteFfiWebOptions(inMemory:true,sqlite3WasmUri:Uri.parse(_wasmUri.toDart)));
  sqflite.databaseFactory=_factory;
}
Future<String> prepareDictionary(String root,String name) async {
  debugPrint('PWA_DB_IMPORT_START');
  final bytes=await rootBundle.load('assets/learning-demo.sqlite');
  await _factory.writeDatabaseBytes(name,bytes.buffer.asUint8List(bytes.offsetInBytes,bytes.lengthInBytes));
  debugPrint('PWA_DB_IMPORT_OK');
  return name;
}
Future<void> restorePreferences(sqflite.Database db) async {
  final raw=browser.window.localStorage.getItem(_prefKey);
  if(raw==null)return;
  final data=jsonDecode(raw) as Map<String,dynamic>;
  await db.transaction((txn) async {
    for(final table in ['pref','bookmark','review_state']){
      final rows=(data[table] as List? ?? const []);
      for(final row in rows)await txn.insert(table,Map<String,Object?>.from(row as Map),conflictAlgorithm:sqflite.ConflictAlgorithm.replace);
    }
  });
}
Future<void> persistPreferences(sqflite.Database db) async {
  final data=<String,Object?>{};
  await db.transaction((txn) async {
    for(final table in ['pref','bookmark','review_state'])data[table]=await txn.query(table);
  });
  browser.window.localStorage.setItem(_prefKey,jsonEncode(data));
}
void finishNativeSmoke(){}
bool get browserSmoke=>Uri.base.queryParameters['smoke']=='1';
bool get expectSavedSmoke=>Uri.base.queryParameters['expectSaved']=='1';
