"""Versioned experimental Whitaker headword adapter, no corpus-label feedback."""
from collections import defaultdict,Counter
from audit_generated_forms import norm

# Hand-selected common dictionary forms, not derived from annotated corpus.
ANCHORS=("ego","tu","nos","uos","is","idem","hic","ille","iste","ipse","qui","quis",
         "uter","aliquis","quidam","quisquam","quisque","quicumque","quisquis","sui","se")
def pronoun_anchors(parser):
    """Match only existing nonzero upstream lexical identities to their citation forms.
    Ambiguous anchors remain ambiguous. Do not equate stem strings across identities.
    Reflexive se/sui use attested oblique cases; nos/uos allow plural nominative.
    """
    index=defaultdict(set);errors=Counter()
    for anchor in ANCHORS:
        try:analyses=parser.parse(anchor).get_analyses()
        except (KeyError,IndexError,ValueError,TypeError) as e:
            errors[type(e).__name__]+=1;continue
        for a in analyses:
            lex=a.lexeme
            if lex.id<=0 or lex.wordType.name!="PRON" or a.enclitic:continue
            allowed={"GEN"} if anchor=="sui" else {"ACC","ABL"} if anchor=="se" else {"NOM"}
            for inf in a.inflections:
                if inf.wordType.name!="PRON":continue
                case=inf.features.get("Case")
                if case is None or case.name not in allowed:continue
                # Require the full surface from this analysis (no inferred affix stripping).
                if norm(inf.stem+inf.affix)!=norm(anchor):continue
                index[lex.id].add(norm(anchor))
    return dict(index),{"anchors":len(ANCHORS),"linked_ids":len(index),"ambiguous_ids":sum(len(v)>1 for v in index.values()),
        "matched_anchors":len(set().union(*index.values()) if index else set()),"errors":dict(errors)}

def heads_for(lex,infl,finder,esse,pronouns,version):
    from benchmark_whitaker_features import improved_head
    from run_whitaker_comparison import head_candidate
    if version not in {"v1","v2","v3"}:raise ValueError("invalid adapter")
    head=head_candidate(lex,finder) if version=="v1" else improved_head(lex,infl,finder,esse)
    result={head} if head else set()
    if version=="v3" and lex.wordType.name=="PRON" and infl.wordType.name=="PRON":
        result.update(pronouns.get(lex.id,set()))
    return result

def analyze_versions(parser,finder,wanted,versions=("v1","v2","v3")):
    from benchmark_whitaker_features import esse_index,map_features
    from whitakers_words.data.esse import esse
    sum_index=esse_index(esse)
    pronouns,anchor_stats=pronoun_anchors(parser) if "v3" in versions else ({},{})
    links={v:defaultdict(set) for v in versions};features={v:defaultdict(list) for v in versions}
    stats=Counter();errors=Counter()
    for word in sorted(wanted):
        try:analyses=parser.parse(word).get_analyses()
        except (KeyError,IndexError,ValueError,TypeError) as e:
            errors[type(e).__name__]+=1;continue
        stats["recognized_types"]+=bool(analyses)
        for a in analyses:
            for inf in a.inflections:
                mapped=map_features(inf)
                for v in versions:
                    for head in heads_for(a.lexeme,inf,finder,sum_index,pronouns,v):
                        links[v][word].add(head);features[v][word].append((head,mapped))
    return links,features,{"requested_types":len(wanted),**stats,"parse_errors":dict(errors),"pronoun_anchors":anchor_stats}
