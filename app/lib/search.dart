String latinKey(String input) {
  const groups = {
    'a': 'āăáàâäãå', 'e':'ēĕéèêë', 'i':'īĭíìîïj',
    'o':'ōŏóòôöõ', 'u':'ūŭúùûüv', 'y':'ȳýÿ',
  };
  var s = input.trim().toLowerCase().replaceAll(RegExp(r'[\u0300-\u036f]'), '');
  for (final g in groups.entries) {
    for (final ch in g.value.split('')) {s=s.replaceAll(ch,g.key);}
  }
  return s;
}
int editDistance(String a, String b) {
  final m=List.generate(a.length+1,(_)=>List<int>.filled(b.length+1,0));
  for(var i=0;i<=a.length;i++){m[i][0]=i;}
  for(var j=0;j<=b.length;j++){m[0][j]=j;}
  int min(int x,int y)=>x<y?x:y;
  for(var i=1;i<=a.length;i++){
    for(var j=1;j<=b.length;j++){
      m[i][j]=min(min(m[i-1][j]+1,m[i][j-1]+1),m[i-1][j-1]+(a[i-1]==b[j-1]?0:1));
      if(i>1 && j>1 && a[i-1]==b[j-2] && a[i-2]==b[j-1]){m[i][j]=min(m[i][j],m[i-2][j-2]+1);}
    }
  }
  return m[a.length][b.length];
}
class SearchHit {
  final int id,tier,distance;
  final String lemma,pos,paradigm;
  final List<String> analyses;
  final bool segmented;
  const SearchHit({required this.id,required this.lemma,required this.pos,required this.paradigm,
    required this.tier,this.distance=0,this.analyses=const [],this.segmented=false});
}
List<SearchHit> rankHits(Iterable<SearchHit> hits){
  final out=hits.toList();
  out.sort((a,b){
    final t=a.tier.compareTo(b.tier);if(t!=0)return t;
    final d=a.distance.compareTo(b.distance);if(d!=0)return d;
    final w=a.lemma.compareTo(b.lemma);if(w!=0)return w;
    return a.id.compareTo(b.id);
  });
  return out;
}

const protectedEnclitics={'atque','neque','namque','itaque','quoque','quisque','uterque','ubique','undique','usque','denique','absque','quicumque','qualiscumque','quacumque','ubicumque','utcumque','quandocumque','quaecumque','quodcumque','quique','aliquisque','quinque','torque','siue','neue','salue','caue','aue','bene','male','paene','sine','pane','mane'};
Map<String,String> encliticCandidates(String word){
  final k=latinKey(word);
  if(protectedEnclitics.contains(k))return {};
  const suffixes={'que':'-que: e','ue':'-ve: o','ne':'-ne: particella interrogativa'};
  return {for(final s in suffixes.entries)if(k.endsWith(s.key)&&k.length-s.key.length>=2)k.substring(0,k.length-s.key.length):s.value};
}


/// Reverse search ranks lexical glosses above contextual mentions.
/// Italian normalization deliberately does not merge Latin i/j or u/v.
int? italianMatchTier(String query,String text) {
  String norm(String x)=>x.toLowerCase().trim().replaceAll(RegExp(r'\s+'),' ');
  final q=norm(query);
  if(q.isEmpty||!RegExp(r'[a-zàèéìòóù]').hasMatch(q))return null;
  final t=norm(text);
  final word=RegExp(r'(^|[^a-zàèéìòóù])'+RegExp.escape(q)+r'(?=$|[^a-zàèéìòóù])');
  if(!word.hasMatch(t))return null;
  String clean(String x)=>norm(x).replaceAll(RegExp(r'^[\s“"«]+|[\s”"».,;:]+$'),'');
  if(clean(t)==q)return 0;
  // Only short independent gloss segments qualify as close matches.
  for(final part in t.split(RegExp(r'[,;/\n]'))){
    final g=clean(part);
    if(g==q)return 0;
    final bare=g.replaceFirst(RegExp(r"^(?:il |lo |la |i |gli |le |un |uno |una |l'|un')"),'');
    if(bare==q)return 1;
    if(bare.startsWith(q+' ')&&bare.split(' ').length<=3&&!RegExp(r'\b(?:che|per|con|in|di|da|a|del|della)\b').hasMatch(bare.substring(q.length)))return 1;
  }
  return 2;
}

/// B148 diagnostic: only break ties within each existing relevance tier.
List<SearchHit> rankItalianExperiment(String query, Iterable<SearchHit> hits) {
  final ranked=rankHits(hits);
  final infinitive=RegExp(r'^[a-zàèéìòóù]{2,}(?:are|ere|ire|arsi|ersi|irsi)$');
  if(!infinitive.hasMatch(query.trim().toLowerCase()))return ranked;
  bool verb(SearchHit h)=>RegExp(r'^verb(?:o|um)?(?:$|[ .,(])',
    caseSensitive:false).hasMatch(h.pos.trim());
  final exact=ranked.where((h)=>h.tier==0&&verb(h)).toList();
  if(exact.isEmpty)return ranked;
  return [...exact,...ranked.where((h)=>!(h.tier==0&&verb(h)))];
}
