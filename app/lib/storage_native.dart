import 'dart:io';
import 'package:flutter/services.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:sqflite/sqflite.dart' as sqflite;
Future<void> initialize() async {
  if (!Platform.isLinux) return;
  sqfliteFfiInit();
  sqflite.databaseFactory=databaseFactoryFfi;
  final home=Platform.environment['HOME'];
  final xdg=Platform.environment['XDG_DATA_HOME'];
  if (home==null && (xdg==null || xdg.isEmpty)) throw StateError('HOME/XDG_DATA_HOME missing');
  final root=(xdg!=null&&xdg.isNotEmpty?xdg:home!+'/.local/share')+'/latinoitaliano';
  await Directory(root).create(recursive:true);
  await databaseFactoryFfi.setDatabasesPath(root);
}
Future<String> prepareDictionary(String root,String name) async {
  await Directory(root).create(recursive:true);
  final path=p.join(root,name);
  if(!await File(path).exists()) {
    final bytes=await rootBundle.load('assets/learning-demo.sqlite');
    final tmp=File('$path.tmp');
    await tmp.writeAsBytes(bytes.buffer.asUint8List(bytes.offsetInBytes,bytes.lengthInBytes),flush:true);
    await tmp.rename(path);
  }
  return path;
}
void finishNativeSmoke(){stdout.writeln('LINUX_SMOKE_OK');exit(0);}
bool get browserSmoke=>false;

Future<void> restorePreferences(sqflite.Database db) async {}
Future<void> persistPreferences(sqflite.Database db) async {}
bool get expectSavedSmoke=>false;
