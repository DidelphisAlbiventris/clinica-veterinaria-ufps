import { PAGE_SIZE } from "../config";

export default function Paginacion({ data, page, onPage }) {
  const total = Math.max(1, Math.ceil((data?.count ?? 0) / PAGE_SIZE));
  return (
    <nav className="paginacion" aria-label="Paginación">
      <span>{data?.count ?? 0} resultados</span>
      <span>
        <button disabled={!data?.previous} onClick={() => onPage(page - 1)}>‹ Anterior</button>{" "}
        Página {page} de {total}{" "}
        <button disabled={!data?.next} onClick={() => onPage(page + 1)}>Siguiente ›</button>
      </span>
    </nav>
  );
}
