package com.example.catalog_service.controller;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import java.util.List;

/**
 * MS-3: Catalog & Inventory Service (Decomposed from monolithic OrderService + ProdukRepository)
 * Deployed On-Premises alongside MySQL (db_order_ai) for ACID stock updates.
 */
@RestController
@RequestMapping("/api/produk")
public class CatalogInventoryController {

    private final ProdukRepository produkRepository;

    public CatalogInventoryController(ProdukRepository produkRepository) {
        this.produkRepository = produkRepository;
    }

    @GetMapping
    public ResponseEntity<List<Produk>> getAllProduk() {
        return ResponseEntity.ok(produkRepository.findAll());
    }

    @PostMapping("/{id}/reserve")
    public ResponseEntity<Boolean> reserveStock(@PathVariable Long id, @RequestParam int jumlah) {
        return produkRepository.findById(id)
            .map(produk -> {
                if (produk.getStok() >= jumlah) {
                    produk.setStok(produk.getStok() - jumlah);
                    produkRepository.save(produk);
                    return ResponseEntity.ok(true);
                }
                return ResponseEntity.ok(false);
            })
            .orElse(ResponseEntity.notFound().build());
    }
}
