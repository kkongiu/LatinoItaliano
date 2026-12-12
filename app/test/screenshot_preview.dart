import 'dart:io';
import 'dart:ui' as ui;
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:latino_italiano/main.dart';
import 'package:latino_italiano/repository.dart';

void main() {
  testWidgets('capture real dictionary screen at tablet size', (tester) async {
    tester.view.physicalSize=const Size(1280,800);
    tester.view.devicePixelRatio=1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    late Database dictionary,prefs;
    late DictionaryRepository repo;
    await tester.runAsync(() async {
      final font=FontLoader('PreviewSans');
      font.addFont(Future.value(ByteData.sublistView(
        File('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf').readAsBytesSync())));
      await font.load();
      final icons=FontLoader('MaterialIcons');
      final sdk=Platform.environment['FLUTTER_ROOT'];
      if(sdk!=null){
        final file=File('$sdk/bin/cache/artifacts/material_fonts/MaterialIcons-Regular.otf');
        if(file.existsSync()){
          icons.addFont(Future.value(ByteData.sublistView(file.readAsBytesSync())));
          await icons.load();
        }
      }
      sqfliteFfiInit();
      dictionary=await databaseFactoryFfi.openDatabase(File('assets/learning-demo.sqlite').absolute.path,options:OpenDatabaseOptions(readOnly:true));
      prefs=await databaseFactoryFfi.openDatabase(inMemoryDatabasePath);
      await prefs.execute('CREATE TABLE pref(k TEXT PRIMARY KEY, v TEXT NOT NULL)');
      await prefs.execute('CREATE TABLE bookmark(entry_id INTEGER PRIMARY KEY)');
      await DictionaryRepository.createReviewTable(prefs);
      repo=DictionaryRepository(dictionary,prefs);
      await repo.save('last_query','puellarum');
    });
    final boundary=GlobalKey();
    await tester.pumpWidget(RepaintBoundary(key:boundary,child:MaterialApp(
      debugShowCheckedModeBanner:false,
      theme:ThemeData(useMaterial3:true,fontFamily:'PreviewSans',colorScheme:ColorScheme.fromSeed(seedColor:const Color(0xff315c73))),
      home:DictionaryScreen(repo:repo,profile:'scientifico-2',focus:false,dark:false,
        remember:true,scale:1,spacing:1.5,letters:0,onSetting:repo.save),
    )));
    Future<void> settleIo() async {
      for(var i=0;i<5;i++){
        await tester.runAsync(() async {await Future<void>.delayed(const Duration(milliseconds:150));});
        await tester.pump(const Duration(milliseconds:200));
      }
    }
    await settleIo();
    expect(find.text('puella'),findsOneWidget);
    await tester.tap(find.text('puella'));
    await settleIo();
    final expansion=find.textContaining('Come riconoscerla:');
    expect(expansion,findsWidgets);
    await tester.tap(expansion.first);
    await settleIo();
    expect(find.text('puella, puellae'),findsOneWidget);
    await tester.runAsync(() async {
      final render=boundary.currentContext!.findRenderObject()! as RenderRepaintBoundary;
      final image=await render.toImage(pixelRatio:1);
      final bytes=await image.toByteData(format:ui.ImageByteFormat.png);
      File('tablet-screenshot.png').writeAsBytesSync(bytes!.buffer.asUint8List());
      image.dispose();
    });
    await tester.pumpWidget(const SizedBox.shrink());
    await tester.runAsync(() async {await prefs.close();await dictionary.close();});
  });
}
