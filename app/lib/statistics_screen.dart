import 'package:flutter/material.dart';

/// Independent of the network and of user analytics.
class StatisticsScreen extends StatefulWidget {
  final Future<Map<String,int>> Function() load;
  final Future<Map<String,String>> Function()? info;
  const StatisticsScreen({super.key,required this.load,this.info});
  @override State<StatisticsScreen> createState()=>_StatisticsScreenState();
}
class _StatisticsScreenState extends State<StatisticsScreen> {
  late Future<Map<String,int>> data;
  Future<Map<String,String>>? metadata;
  @override void initState(){super.initState();data=widget.load();metadata=widget.info?.call();}
  String format(int n)=>n.toString().replaceAllMapped(RegExp(r'\B(?=(\d{3})+(?!\d))'),(_)=>'.');
  Widget metric(BuildContext context,String title,int value,String description){
    final theme=Theme.of(context);
    return Card(
      child:Padding(padding:const EdgeInsets.all(16),child:Column(
        crossAxisAlignment:CrossAxisAlignment.start,children:[
        Text(title,style:theme.textTheme.titleMedium),
        const SizedBox(height:8),
        Text(format(value),style:theme.textTheme.headlineMedium?.copyWith(fontWeight:FontWeight.w700,color:theme.colorScheme.primary)),
        const SizedBox(height:4),
        Text(description,style:theme.textTheme.bodyMedium),
      ])));
  }
  @override Widget build(BuildContext context){
    return Scaffold(appBar:AppBar(title:const Text('Statistiche del vocabolario')),
      body:SafeArea(child:FutureBuilder<Map<String,int>>(future:data,builder:(context,snapshot){
        if(snapshot.hasError)return Center(child:Padding(padding:const EdgeInsets.all(20),child:Column(
          mainAxisSize:MainAxisSize.min,children:[const Text('Impossibile leggere le statistiche locali.'),
          FilledButton(onPressed:()=>setState(()=>data=widget.load()),child:const Text('Riprova'))])));
        if(!snapshot.hasData)return const Center(child:CircularProgressIndicator(semanticsLabel:'Calcolo statistiche'));
        final s=snapshot.data!;
        final lemmi=s['lemmi']!;
        final mean=lemmi==0?0.0:s['accezioni']!/lemmi;
        return LayoutBuilder(builder:(context,c){
          final width=(c.maxWidth-40).clamp(0.0,1000.0).toDouble();
          final tileWidth=width>=680?(width-12)/2:width;
          final cards=[
            ('Lemmi',lemmi,'Chiavi lessicali distinte'),
            ('Voci',s['voci']!,'Comprese le omonimie'),
            ('Accezioni italiane',s['accezioni']!,'Significati distinti nel lessico'),
            if(s.containsKey('accezioni_totali')) ('Accezioni totali',s['accezioni_totali']!,'Significati presenti nel database'),
            if(s.containsKey('accezioni_con_testo')) ('Accezioni tradotte',s['accezioni_con_testo']!,'Con almeno un testo italiano non vuoto'),
            if(s.containsKey('accezioni_senza_testo')) ('Accezioni senza traduzione',s['accezioni_senza_testo']!,'Nessun testo italiano non vuoto'),
            if(s.containsKey('accezioni_con_bozza')) ('Accezioni con bozze',s['accezioni_con_bozza']!,'Almeno una traduzione ancora in bozza'),
            if(s.containsKey('paradigmi')) ('Paradigmi acquisiti',s['paradigmi']!,'Voci morfologiche indipendenti'),
            if(s.containsKey('analisi_acquisite')) ('Analisi acquisite',s['analisi_acquisite']!,'Record morfologici delle fonti importate'),
            ('Analisi morfologiche',s['analisi']!,'Combinazioni di forma, lemma e analisi'),
            ('Forme riconoscibili',s['forme']!,'Forme distinte dopo la normalizzazione'),
            ('Esempi d’autore',s['autori']!,'Associazioni tra citazioni e accezioni'),
            ('Esempi didattici',s['esempi']!,'Esempi redazionali'),
            ('Locuzioni',s['locuzioni']!,'Costruzioni e locuzioni annotate'),
            ('Note redazionali',s['note']!,'Annotazioni sulle accezioni'),
            ('Schede grammaticali',s['grammatica']!,'Argomenti grammaticali disponibili'),
          ];
          return ListView(padding:const EdgeInsets.all(20),children:[
            Center(child:ConstrainedBox(constraints:const BoxConstraints(maxWidth:1000),child:Column(
              crossAxisAlignment:CrossAxisAlignment.stretch,children:[
              Text('Il vocabolario installato',style:Theme.of(context).textTheme.headlineSmall),
              const SizedBox(height:8),
              const Text('Dati calcolati dal database locale. Disponibili anche offline.'),
              const Text('Applicazione V4 beta · B096'),
              if(metadata!=null) FutureBuilder<Map<String,String>>(future:metadata,builder:(context,snapshot)=>Text('Database: '+(snapshot.data?['demo_version']??'…'))),
              if(s.containsKey('accezioni_totali')) ...[
                const SizedBox(height:16),
                Text('Copertura italiana: '+((s['accezioni_totali']! == 0 ? 0.0 : 100.0*s['accezioni_con_testo']!/s['accezioni_totali']!)).toStringAsFixed(1).replaceAll('.',',')+'%'),
                LinearProgressIndicator(value:s['accezioni_totali']! == 0 ? 0.0 : s['accezioni_con_testo']!/s['accezioni_totali']!),
                const SizedBox(height:8),
                const Text('La presenza di testo non certifica la correttezza o la completezza della traduzione. Le bozze possono sovrapporsi alle traduzioni presenti.'),
              ],
              const SizedBox(height:16),
              Wrap(spacing:12,runSpacing:12,children:[
                for(final item in cards)SizedBox(width:tileWidth,child:metric(context,item.$1,item.$2,item.$3)),
              ]),
              const SizedBox(height:20),
              Text('Accezioni medie per lemma: '+mean.toStringAsFixed(2).replaceAll('.',',')),
              const SizedBox(height:12),
              const Text('I contenuti sono in revisione. I conteggi non rappresentano una certificazione della qualità linguistica.'),
            ]))),
          ]);
        });
      })));
  }
}
