import heapq
def shortest_safe_path(start,goal,segments):
    graph={}
    for s in segments:
        if s["blocked"]: continue
        graph.setdefault(s["start_node"],[]).append((s["end_node"],float(s["distance"])))
        graph.setdefault(s["end_node"],[]).append((s["start_node"],float(s["distance"])))
    q=[(0,start,[start])]; seen={}
    while q:
        cost,node,path=heapq.heappop(q)
        if node in seen and seen[node]<=cost: continue
        seen[node]=cost
        if node==goal: return {"nodes":path,"distance_km":round(cost,1),"found":True}
        for nxt,w in graph.get(node,[]):
            if nxt not in seen: heapq.heappush(q,(cost+w,nxt,path+[nxt]))
    return {"nodes":[start,goal],"distance_km":None,"found":False}
