graph [
  directed 1
  node [
    id 0
    label "OrderController"
    layer "Controller"
  ]
  node [
    id 1
    label "OrderService"
    layer "Service"
  ]
  node [
    id 2
    label "CustomerOrder"
    layer "Entity"
  ]
  node [
    id 3
    label "CustomerOrderRepository"
    layer "Repository"
  ]
  node [
    id 4
    label "Customer"
    layer "Entity"
  ]
  node [
    id 5
    label "CustomerRepository"
    layer "Repository"
  ]
  node [
    id 6
    label "OrderRequest"
    layer "DTO"
  ]
  node [
    id 7
    label "OrderResponse"
    layer "DTO"
  ]
  node [
    id 8
    label "order-process.bpmn"
    layer "BPMN"
  ]
  node [
    id 9
    label "AiController"
    layer "Controller"
  ]
  node [
    id 10
    label "OrderAiService"
    layer "Service"
  ]
  node [
    id 11
    label "RiwayatChat"
    layer "Entity"
  ]
  node [
    id 12
    label "ChatHistoryRepository"
    layer "Repository"
  ]
  node [
    id 13
    label "ChatRequest"
    layer "DTO"
  ]
  node [
    id 14
    label "ChatResponse"
    layer "DTO"
  ]
  node [
    id 15
    label "Produk"
    layer "Entity"
  ]
  node [
    id 16
    label "ProdukRepository"
    layer "Repository"
  ]
  node [
    id 17
    label "ProdukRequest"
    layer "DTO"
  ]
  node [
    id 18
    label "ProdukResponse"
    layer "DTO"
  ]
  edge [
    source 0
    target 1
    weight 5
    relation "calls"
  ]
  edge [
    source 0
    target 6
    weight 3
    relation "uses_dto"
  ]
  edge [
    source 0
    target 7
    weight 3
    relation "uses_dto"
  ]
  edge [
    source 1
    target 3
    weight 5
    relation "persists"
  ]
  edge [
    source 1
    target 5
    weight 4
    relation "persists"
  ]
  edge [
    source 1
    target 8
    weight 5
    relation "orchestrates"
  ]
  edge [
    source 1
    target 6
    weight 3
    relation "uses_dto"
  ]
  edge [
    source 1
    target 7
    weight 3
    relation "uses_dto"
  ]
  edge [
    source 3
    target 2
    weight 5
    relation "manages"
  ]
  edge [
    source 5
    target 4
    weight 5
    relation "manages"
  ]
  edge [
    source 2
    target 4
    weight 4
    relation "many_to_one"
  ]
  edge [
    source 9
    target 10
    weight 5
    relation "calls"
  ]
  edge [
    source 9
    target 13
    weight 3
    relation "uses_dto"
  ]
  edge [
    source 9
    target 14
    weight 3
    relation "uses_dto"
  ]
  edge [
    source 10
    target 12
    weight 5
    relation "persists"
  ]
  edge [
    source 10
    target 13
    weight 3
    relation "uses_dto"
  ]
  edge [
    source 10
    target 14
    weight 3
    relation "uses_dto"
  ]
  edge [
    source 12
    target 11
    weight 5
    relation "manages"
  ]
  edge [
    source 16
    target 15
    weight 5
    relation "manages"
  ]
  edge [
    source 17
    target 15
    weight 3
    relation "maps_to"
  ]
  edge [
    source 18
    target 15
    weight 4
    relation "maps_from"
  ]
  edge [
    source 16
    target 18
    weight 3
    relation "projects"
  ]
  edge [
    source 16
    target 17
    weight 3
    relation "validates"
  ]
  edge [
    source 1
    target 10
    weight 1
    relation "sync_notif_call"
  ]
  edge [
    source 1
    target 16
    weight 2
    relation "stock_check_write"
  ]
  edge [
    source 1
    target 18
    weight 1
    relation "catalog_read"
  ]
  edge [
    source 10
    target 16
    weight 1
    relation "context_prompt_read"
  ]
  edge [
    source 0
    target 18
    weight 1
    relation "get_all_produk"
  ]
]
