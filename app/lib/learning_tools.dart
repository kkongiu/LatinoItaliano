import 'package:flutter/material.dart';
import 'repository.dart';
import 'search.dart';

class GrammarScreen extends StatelessWidget{
  final DictionaryRepository repo;
  const GrammarScreen({super.key,required this.repo});
  @override Widget build(BuildContext context)=>Scaffold(
    appBar:AppBar(title:const Text('Grammatica')),
    body:SafeArea(child:FutureBuilder<List<Map<String,Object?>>>(
      future:repo.grammarTopics(),builder:(context,snapshot){
        if(snapshot.hasError)return const Center(child:Text('Schede non disponibili.'));
        if(!snapshot.hasData)return const Center(child:CircularProgressIndicator());
        return ListView(padding:const EdgeInsets.all(16),children:[
          const Text('Schede dimostrative di grammatica. Apri una voce per leggere la spiegazione.'),
          const SizedBox(height:12),
          for(final t in snapshot.data!)Card(child:ExpansionTile(title:Text(t['label_it'] as String),
            children:[Padding(padding:const EdgeInsets.all(16),child:Text(t['explanation_it'] as String,style:const TextStyle(height:1.6)))]))
        ]);
      })));
}

class ReviewScreen extends StatefulWidget{
  final DictionaryRepository repo;
  const ReviewScreen({super.key,required this.repo});
  @override State<ReviewScreen> createState()=>_ReviewScreenState();
}
class _ReviewScreenState extends State<ReviewScreen>{
  List<SearchHit> due=[];
  List<Map<String,Object?>> meanings=[];
  bool loading=true,revealed=false;
  String? failure;
  @override void initState(){super.initState();load();}
  Future<void> load() async{
    setState((){loading=true;revealed=false;failure=null;});
    try{
      final cards=await widget.repo.dueBookmarks(DateTime.now().millisecondsSinceEpoch);
      final texts=cards.isEmpty?<Map<String,Object?>>[]:await widget.repo.senses(cards.first.id);
      if(!mounted)return;
      setState((){due=cards;meanings=texts;loading=false;});
    }catch(_){if(mounted)setState((){loading=false;failure='Ripasso non disponibile. Riprova.';});}
  }
  Future<void> grade(bool known) async{
    if(loading||due.isEmpty)return;
    setState(()=>loading=true);
    try{
      await widget.repo.grade(due.first.id,known,DateTime.now().millisecondsSinceEpoch);
      if(mounted)await load();
    }catch(_){if(mounted)setState((){loading=false;failure='Non è stato possibile salvare il ripasso.';});}
  }
  @override Widget build(BuildContext context)=>Scaffold(
    appBar:AppBar(title:const Text('Ripasso facoltativo')),
    body:SafeArea(child:loading?const Center(child:CircularProgressIndicator()):
      failure!=null?Center(child:Column(mainAxisSize:MainAxisSize.min,children:[Text(failure!),FilledButton(onPressed:load,child:const Text('Riprova'))])):
      due.isEmpty?const Center(child:Padding(padding:EdgeInsets.all(24),child:Text('Non ci sono parole da ripassare ora. Puoi salvare altre voci dal vocabolario.'))):
      ListView(padding:const EdgeInsets.all(24),children:[
        const Text('Ricorda il significato senza fretta. Puoi uscire in qualsiasi momento.'),
        const SizedBox(height:24),
        Text(due.first.lemma,style:Theme.of(context).textTheme.headlineLarge),
        Text(due.first.paradigm),
        const SizedBox(height:24),
        if(!revealed)FilledButton(onPressed:()=>setState(()=>revealed=true),child:const Text('Mostra significati'))
        else ...[
          for(final m in meanings)Padding(padding:const EdgeInsets.symmetric(vertical:8),child:Text(m['sort_order'].toString()+'. '+(m['text'] as String),style:const TextStyle(height:1.6))),
          const SizedBox(height:20),
          Wrap(spacing:16,runSpacing:12,children:[
            OutlinedButton(onPressed:()=>grade(false),child:const Text('Da rivedere')),
            FilledButton(onPressed:()=>grade(true),child:const Text('Ricordata')),
          ]),
        ],
        const SizedBox(height:24),
        const Text('Le scadenze sono locali e non generano notifiche. Le voci del prototipo non sono ancora validate.')
      ])));
}
