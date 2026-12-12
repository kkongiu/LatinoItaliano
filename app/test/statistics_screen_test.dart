import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:latino_italiano/statistics_screen.dart';
void main(){
  testWidgets('statistics screen shows locale-formatted counts and supports scrolling',(tester)async{
    await tester.pumpWidget(MaterialApp(home:StatisticsScreen(load:()async=>{'lemmi':4503,'voci':4528,'accezioni':5998,'analisi':106265,'forme':34000,'autori':15,'esempi':10,'locuzioni':12,'note':12,'grammatica':20})));
    await tester.pumpAndSettle();
    expect(find.text('Statistiche del vocabolario'),findsOneWidget);
    expect(find.text('Lemmi'),findsOneWidget);
    expect(find.text('4.503'),findsOneWidget);
    expect(tester.takeException(),isNull);
    await tester.scrollUntilVisible(find.text('Accezioni medie per lemma: 1,33'),400,scrollable:find.byType(Scrollable).first);
    expect(find.text('Accezioni medie per lemma: 1,33'),findsOneWidget);
    expect(tester.takeException(),isNull);
  });
}
