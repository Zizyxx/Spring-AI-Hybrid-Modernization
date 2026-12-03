package com.example.order_service.service;

import org.camunda.bpm.engine.RuntimeService;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;
import java.util.Map;

/**
 * MS-1: Order & BPMN Service (Refactored from monolithic OrderService)
 * Replaces direct ProdukRepository and OrderAiService injection with decoupled REST clients
 * targeting On-Prem Catalog Service and Public-Cloud Spring AI Assistant Service.
 */
@Service
public class OrderBpmnServiceRefactored {

    private final CustomerOrderRepository orderRepository;
    private final RuntimeService camundaRuntimeService;
    private final RestClient catalogClient;
    private final RestClient aiAssistantClient;

    public OrderBpmnServiceRefactored(
            CustomerOrderRepository orderRepository,
            RuntimeService camundaRuntimeService,
            @Value("${CATALOG_SERVICE_URL}") String catalogUrl,
            @Value("${AI_ASSISTANT_SERVICE_URL}") String aiUrl) {
        this.orderRepository = orderRepository;
        this.camundaRuntimeService = camundaRuntimeService;
        this.catalogClient = RestClient.create(catalogUrl);
        this.aiAssistantClient = RestClient.create(aiUrl);
    }

    public CustomerOrder validasiStokPesanan(Long orderId) {
        CustomerOrder pesanan = orderRepository.findById(orderId).orElseThrow();
        Boolean stokAda = catalogClient.post()
                .uri("/api/produk/{id}/reserve?jumlah={qty}", pesanan.getProdukId(), pesanan.getJumlah())
                .retrieve()
                .body(Boolean.class);

        pesanan.setStatus(Boolean.TRUE.equals(stokAda) ? "DIPROSES" : "DIBATALKAN");

        // Non-blocking fallback to Public Cloud Spring AI Assistant (Groq LLM)
        String catatanAi;
        try {
            catatanAi = aiAssistantClient.post()
                    .uri("/api/ai/notify")
                    .body(Map.of("pelanggan", pesanan.getNamaPelanggan(), "status", pesanan.getStatus()))
                    .retrieve()
                    .body(String.class);
        } catch (Exception ex) {
            catatanAi = "Notifikasi AI fallback aktif (layanan cloud sedang tidak tersedia).";
        }
        pesanan.setCatatanAi(catatanAi);

        // Complete Camunda BPMN Process_1xa8bbf variable evaluation
        camundaRuntimeService.setVariable(pesanan.getProcessInstanceId(), "stokAda", Boolean.TRUE.equals(stokAda));
        return orderRepository.save(pesanan);
    }
}
