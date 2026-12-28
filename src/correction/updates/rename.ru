# Replaces the IRI from the subject column with the IRI from the object
# column in every triple
DELETE { ?s ?p ?o }
INSERT { ?s2 ?p2 ?o2 }
WHERE {
    ?s ?p ?o .
    FILTER (?s = ?subject || ?p = ?subject || ?o = ?subject)
    BIND (IF(?s = ?subject, ?object, ?s) AS ?s2)
    BIND (IF(?p = ?subject, ?object, ?p) AS ?p2)
    BIND (IF(?o = ?subject, ?object, ?o) AS ?o2)
}
