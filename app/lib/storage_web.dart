import 'package:flutter/services.dart';
import 'package:sqflite/sqflite.dart' as sqflite;
import 'package:sqflite_common_ffi_web/sqflite_ffi_web.dart';
Future<void> initialize() async {
  sqflite.databaseFactory=databaseFactoryFfiWebNoWebWorker;
}
Future<String> prepareDictionary(String root,String name) async {
  final factory=databaseFactoryFfiWebNoWebWorker;
  if(!await factory.databaseExists(name)){
    final bytes=await rootBundle.load('assets/learning-demo.sqlite');
    await factory.writeDatabaseBytes(name,bytes.buffer.asUint8List(bytes.offsetInBytes,bytes.lengthInBytes));
  }
  return name;
}
void finishNativeSmoke(){}
bool get browserSmoke=>Uri.base.queryParameters['smoke']=='1';
