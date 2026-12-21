-- Atribuição opcional por geração concluída. Eventos antigos ficam sem identificação.
-- A mesma lista de geradores é usada na validação do servidor.
ALTER TABLE studio_traffic_events ADD COLUMN tool_id TEXT CHECK(tool_id IS NULL OR
 (kind='generated' AND tool_id IN ('cortador-carimbo','ejetor-brigadeiro','forma-silicone','termomoldagem','miniatura-relevo','etiqueta-lapis','chaveiro-nome','marcador-taca','placa-colorir')));
ALTER TABLE studio_internal_events ADD COLUMN tool_id TEXT CHECK(tool_id IS NULL OR
 (kind='generated' AND tool_id IN ('cortador-carimbo','ejetor-brigadeiro','forma-silicone','termomoldagem','miniatura-relevo','etiqueta-lapis','chaveiro-nome','marcador-taca','placa-colorir')));
