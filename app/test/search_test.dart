import 'package:flutter_test/flutter_test.dart';
import 'package:latino_italiano/search.dart';
void main(){
  test('normalizes quantities and traditional spelling',(){
    expect(latinKey(' RĒS '),'res');
    expect(latinKey('Jus'),'ius');
    expect(latinKey('VIRTŪS'),'uirtus');
  });
  test('edit distance accepts typo and transposition',(){
    expect(editDistance('puela','puella'),1);
    expect(editDistance('rsoa','rosa'),1);
    expect(editDistance('abc','xyz'),3);
  });
  test('exact before form, prefix and typo; distinct homonyms survive',(){
    SearchHit h(int id,int t)=>SearchHit(id:id,lemma:'vis',pos:'test',paradigm:'',tier:t);
    expect(rankHits([h(4,3),h(2,1),h(1,0),h(3,0)]).map((x)=>x.id),[1,3,2,4]);
  });
}
