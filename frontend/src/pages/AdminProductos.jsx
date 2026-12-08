import React, { useState, useEffect } from 'react';
import { api, resolveImageUrl } from '../services/api';
import { SubirImagenModal } from '../components/SubirImagenModal';

const PRODUCTO_VACIO = {
  nombre: '',
  precio_final: '',
  cuotas_cantidad: 3,
  cuotas_valor: '',
  garantia_meses: 1,
  stock: 20,
  descripcion: '',
  categoria: 'Pastelería',
};

const ESTADOS_PEDIDO = ['pendiente', 'listo para entregar', 'cancelado'];

function colorEstado(estado) {
  switch (estado) {
    case 'listo para entregar':
      return { bg: '#ecfdf5', color: '#065f46', border: '#a7f3d0' };
    case 'cancelado':
      return { bg: '#fef2f2', color: '#991b1b', border: '#fecaca' };
    default:
      return { bg: '#fffbeb', color: '#92400e', border: '#fde68a' };
  }
}

export function AdminProductos() {
  const [tabActiva, setTabActiva] = useState('productos');

  // Estado Productos
  const [productos, setProductos] = useState([]);
  const [loadingProductos, setLoadingProductos] = useState(true);
  const [formProducto, setFormProducto] = useState(PRODUCTO_VACIO);
  const [productoEditandoId, setProductoEditandoId] = useState(null);
  const [guardandoProducto, setGuardandoProducto] = useState(false);
  const [productoParaFoto, setProductoParaFoto] = useState(null);

  // Estado Pedidos
  const [pedidos, setPedidos] = useState([]);
  const [loadingPedidos, setLoadingPedidos] = useState(false);
  const [actualizandoPedidoId, setActualizandoPedidoId] = useState(null);

  // Mensajes globales
  const [error, setError] = useState(null);
  const [mensajeExito, setMensajeExito] = useState(null);

  useEffect(() => {
    cargarProductos();
  }, []);

  useEffect(() => {
    if (tabActiva === 'pedidos') {
      cargarPedidos();
    }
  }, [tabActiva]);

  const cargarProductos = async () => {
    try {
      setLoadingProductos(true);
      setError(null);
      const data = await api.productos.listar();
      setProductos(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err.message || 'Error al cargar productos.');
    } finally {
      setLoadingProductos(false);
    }
  };

  const cargarPedidos = async () => {
    try {
      setLoadingPedidos(true);
      setError(null);
      const data = await api.pedidos.listarTodos();
      setPedidos(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err.message || 'Error al cargar pedidos.');
    } finally {
      setLoadingPedidos(false);
    }
  };

  const resetFormProducto = () => {
    setFormProducto(PRODUCTO_VACIO);
    setProductoEditandoId(null);
  };

  const handleSeleccionarEditar = (p) => {
    setError(null);
    setMensajeExito(null);
    setProductoEditandoId(p.id);
    setFormProducto({
      nombre: p.nombre || '',
      precio_final: p.precio_final ?? '',
      cuotas_cantidad: p.cuotas_cantidad ?? 3,
      cuotas_valor: p.cuotas_valor ?? '',
      garantia_meses: p.garantia_meses ?? 1,
      stock: p.stock ?? 0,
      descripcion: p.descripcion || '',
      categoria: p.categoria || 'Pastelería',
    });
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleGuardarProducto = async (e) => {
    e.preventDefault();
    if (guardandoProducto) return;

    const precioFinal = parseFloat(formProducto.precio_final);
    const cuotasCant = parseInt(formProducto.cuotas_cantidad, 10) || 1;
    const cuotasValRaw = formProducto.cuotas_valor === '' ? precioFinal / cuotasCant : parseFloat(formProducto.cuotas_valor);

    const payload = {
      nombre: formProducto.nombre.trim(),
      precio_final: precioFinal,
      cuotas_cantidad: cuotasCant,
      cuotas_valor: Number(cuotasValRaw.toFixed(2)),
      garantia_meses: parseInt(formProducto.garantia_meses, 10) || 0,
      stock: parseInt(formProducto.stock, 10) || 0,
      descripcion: formProducto.descripcion,
      categoria: formProducto.categoria,
    };

    try {
      setGuardandoProducto(true);
      setError(null);
      setMensajeExito(null);

      if (productoEditandoId) {
        const actualizado = await api.productos.actualizar(productoEditandoId, payload);
        setMensajeExito(`¡Producto '${actualizado.nombre}' (#${actualizado.id}) actualizado exitosamente!`);
      } else {
        const creado = await api.productos.crear(payload);
        setMensajeExito(`¡Producto '${creado.nombre}' creado exitosamente con ID #${creado.id}!`);
      }

      resetFormProducto();
      await cargarProductos();
    } catch (err) {
      setError(err.message || 'Error al guardar el producto.');
    } finally {
      setGuardandoProducto(false);
    }
  };

  const handleEliminarProducto = async (producto) => {
    if (!window.confirm(`¿Eliminar el producto "${producto.nombre}" (#${producto.id})?`)) {
      return;
    }

    try {
      setError(null);
      setMensajeExito(null);
      await api.productos.eliminar(producto.id);
      if (productoEditandoId === producto.id) {
        resetFormProducto();
      }
      setProductos((prev) => prev.filter((item) => item.id !== producto.id));
      setMensajeExito(`Producto '${producto.nombre}' eliminado del catálogo.`);
      await cargarProductos();
    } catch (err) {
      setError(err.message || 'No se pudo eliminar el producto.');
    }
  };

  const handleUploadSuccess = (productoActualizado) => {
    setMensajeExito(`¡Imagen subida exitosamente para '${productoActualizado.nombre}'!`);
    cargarProductos();
  };

  const handleCambiarEstadoPedido = async (pedidoId, nuevoEstado) => {
    if (actualizandoPedidoId === pedidoId) return;
    try {
      setActualizandoPedidoId(pedidoId);
      setError(null);
      setMensajeExito(null);
      const actualizado = await api.pedidos.cambiarEstado(pedidoId, nuevoEstado);
      setPedidos((prev) => prev.map((p) => (p.id === pedidoId ? actualizado : p)));
      setMensajeExito(`Pedido #${pedidoId} actualizado a "${actualizado.estado}".`);
      if (nuevoEstado === 'cancelado') {
        cargarProductos();
      }
    } catch (err) {
      setError(err.message || 'Error al actualizar el estado del pedido.');
    } finally {
      setActualizandoPedidoId(null);
    }
  };

  return (
    <div style={{ maxWidth: '1080px', margin: '40px auto', padding: '36px 24px', background: '#fff', borderRadius: '16px', boxShadow: '0 8px 30px rgba(0,0,0,0.06)' }}>
      <div style={{ borderBottom: '1px solid #e2e8f0', paddingBottom: '16px', marginBottom: '20px' }}>
        <h1 style={{ fontSize: '1.8rem', color: 'var(--choco-dark)' }}>
          Panel de Administración — Dulce Vicio ⚙️
        </h1>
        <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem', marginTop: '4px' }}>
          Gestión integral de catálogo, imágenes seguras y control de estados de pedidos.
        </p>
      </div>

      {/* Pestañas de navegación del Panel Admin */}
      <div role="tablist" aria-label="Secciones de administración" style={{ display: 'flex', gap: '12px', marginBottom: '24px', borderBottom: '2px solid #f1f5f9', paddingBottom: '12px' }}>
        <button
          type="button"
          role="tab"
          aria-selected={tabActiva === 'productos'}
          className={tabActiva === 'productos' ? 'btn-primary' : 'btn-secondary'}
          onClick={() => { setTabActiva('productos'); setError(null); setMensajeExito(null); }}
        >
          🍰 Gestión de Productos
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tabActiva === 'pedidos'}
          className={tabActiva === 'pedidos' ? 'btn-primary' : 'btn-secondary'}
          onClick={() => { setTabActiva('pedidos'); setError(null); setMensajeExito(null); }}
        >
          📦 Gestión de Pedidos
        </button>
      </div>

      {mensajeExito && (
        <div style={{ background: '#ecfdf5', border: '1px solid #a7f3d0', color: '#065f46', padding: '12px', borderRadius: '10px', fontSize: '0.9rem', marginBottom: '20px' }}>
          ✅ {mensajeExito}
        </div>
      )}

      {error && (
        <div style={{ background: '#fef2f2', border: '1px solid #fecaca', color: '#991b1b', padding: '12px', borderRadius: '10px', fontSize: '0.9rem', marginBottom: '20px' }}>
          ⚠️ {error}
        </div>
      )}

      {tabActiva === 'productos' && (
        <section>
          {/* Formulario Crear / Editar Producto */}
          <div style={{ background: '#faf6f3', padding: '24px', borderRadius: '12px', marginBottom: '32px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h3 style={{ fontSize: '1.2rem', color: 'var(--choco-dark)' }}>
                {productoEditandoId ? `✏️ Editando Producto #${productoEditandoId}` : '+ Agregar Nuevo Postre al Catálogo'}
              </h3>
              {productoEditandoId && (
                <button type="button" className="btn-secondary" onClick={resetFormProducto} style={{ padding: '6px 12px', fontSize: '0.82rem' }}>
                  Cancelar edición
                </button>
              )}
            </div>

            <form onSubmit={handleGuardarProducto} style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px' }}>
              <div>
                <label className="form-label" htmlFor="prod-nombre">Nombre *</label>
                <input
                  id="prod-nombre"
                  type="text"
                  className="form-control"
                  required
                  placeholder="Ej: Cheesecake de Frutos Rojos"
                  value={formProducto.nombre}
                  onChange={(e) => setFormProducto({ ...formProducto, nombre: e.target.value })}
                  disabled={guardandoProducto}
                />
              </div>

              <div>
                <label className="form-label" htmlFor="prod-precio">Precio Final ($) *</label>
                <input
                  id="prod-precio"
                  type="number"
                  step="0.01"
                  min="1"
                  className="form-control"
                  required
                  placeholder="5500"
                  value={formProducto.precio_final}
                  onChange={(e) => setFormProducto({ ...formProducto, precio_final: e.target.value })}
                  disabled={guardandoProducto}
                />
              </div>

              <div>
                <label className="form-label" htmlFor="prod-cuotas-cant">Cuotas (cantidad) *</label>
                <input
                  id="prod-cuotas-cant"
                  type="number"
                  min="1"
                  className="form-control"
                  required
                  value={formProducto.cuotas_cantidad}
                  onChange={(e) => setFormProducto({ ...formProducto, cuotas_cantidad: e.target.value })}
                  disabled={guardandoProducto}
                />
              </div>

              <div>
                <label className="form-label" htmlFor="prod-cuotas-val">Valor de Cuota ($)</label>
                <input
                  id="prod-cuotas-val"
                  type="number"
                  step="0.01"
                  min="0"
                  className="form-control"
                  placeholder="Auto"
                  value={formProducto.cuotas_valor}
                  onChange={(e) => setFormProducto({ ...formProducto, cuotas_valor: e.target.value })}
                  disabled={guardandoProducto}
                />
              </div>

              <div>
                <label className="form-label" htmlFor="prod-garantia">Garantía (meses) *</label>
                <input
                  id="prod-garantia"
                  type="number"
                  min="0"
                  className="form-control"
                  required
                  value={formProducto.garantia_meses}
                  onChange={(e) => setFormProducto({ ...formProducto, garantia_meses: e.target.value })}
                  disabled={guardandoProducto}
                />
              </div>

              <div>
                <label className="form-label" htmlFor="prod-stock">Stock *</label>
                <input
                  id="prod-stock"
                  type="number"
                  min="0"
                  className="form-control"
                  required
                  value={formProducto.stock}
                  onChange={(e) => setFormProducto({ ...formProducto, stock: e.target.value })}
                  disabled={guardandoProducto}
                />
              </div>

              <div>
                <label className="form-label" htmlFor="prod-categoria">Categoría</label>
                <select
                  id="prod-categoria"
                  className="form-control"
                  value={formProducto.categoria}
                  onChange={(e) => setFormProducto({ ...formProducto, categoria: e.target.value })}
                  disabled={guardandoProducto}
                >
                  <option value="Pastelería">Pastelería</option>
                  <option value="Chocolatería">Chocolatería</option>
                  <option value="Postres Fríos">Postres Fríos</option>
                  <option value="Postres Tradicionales">Postres Tradicionales</option>
                  <option value="Favoritos Argentinos">Favoritos Argentinos</option>
                  <option value="Cookies & Bocados">Cookies & Bocados</option>
                </select>
              </div>

              <div style={{ gridColumn: '1 / -1' }}>
                <label className="form-label" htmlFor="prod-desc">Descripción</label>
                <input
                  id="prod-desc"
                  type="text"
                  className="form-control"
                  placeholder="Detalle de ingredientes y notas de sabor..."
                  value={formProducto.descripcion}
                  onChange={(e) => setFormProducto({ ...formProducto, descripcion: e.target.value })}
                  disabled={guardandoProducto}
                />
              </div>

              <div style={{ gridColumn: '1 / -1', display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '8px' }}>
                <button type="submit" className="btn-primary" disabled={guardandoProducto}>
                  {guardandoProducto
                    ? 'Guardando...'
                    : productoEditandoId
                      ? 'Actualizar Producto 💾'
                      : 'Guardar Producto ✨'}
                </button>
              </div>
            </form>
          </div>

          {/* Listado de Productos */}
          <h3 style={{ fontSize: '1.2rem', marginBottom: '16px', color: 'var(--choco-dark)' }}>
            Catálogo Activo ({productos.length} productos)
          </h3>

          {loadingProductos ? (
            <div style={{ textAlign: 'center', padding: '40px' }}>Cargando productos...</div>
          ) : (
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.9rem' }}>
                <thead>
                  <tr style={{ background: '#f8fafc', borderBottom: '2px solid #e2e8f0', textAlign: 'left' }}>
                    <th style={{ padding: '12px' }}>ID</th>
                    <th style={{ padding: '12px' }}>Postre</th>
                    <th style={{ padding: '12px' }}>Precio / Cuotas</th>
                    <th style={{ padding: '12px' }}>Garantía</th>
                    <th style={{ padding: '12px' }}>Stock</th>
                    <th style={{ padding: '12px' }}>Imagen</th>
                    <th style={{ padding: '12px', textAlign: 'center' }}>Acciones</th>
                  </tr>
                </thead>
                <tbody>
                  {productos.map((p) => (
                    <tr key={p.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                      <td style={{ padding: '12px', fontWeight: 700 }}>#{p.id}</td>
                      <td style={{ padding: '12px' }}>
                        <strong>{p.nombre}</strong>
                        <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>{p.categoria}</div>
                      </td>
                      <td style={{ padding: '12px' }}>
                        <strong>${Number(p.precio_final).toLocaleString('es-AR')}</strong>
                        <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                          {p.cuotas_cantidad}x ${Number(p.cuotas_valor).toLocaleString('es-AR')}
                        </div>
                      </td>
                      <td style={{ padding: '12px' }}>{p.garantia_meses} mes(es)</td>
                      <td style={{ padding: '12px' }}>
                        <span style={{ color: p.stock > 0 ? '#059669' : '#dc2626', fontWeight: 700 }}>
                          {p.stock} un.
                        </span>
                      </td>
                      <td style={{ padding: '12px' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                          <img
                            src={resolveImageUrl(p.imagen_url)}
                            alt={p.nombre}
                            style={{ width: '40px', height: '40px', objectFit: 'cover', borderRadius: '6px', border: '1px solid #e2e8f0' }}
                            onError={(e) => { e.target.src = '/assets/images/logo.svg'; }}
                          />
                          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', maxWidth: '130px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                            {p.imagen_url || 'Sin imagen'}
                          </span>
                        </div>
                      </td>
                      <td style={{ padding: '12px', textAlign: 'center' }}>
                        <div style={{ display: 'flex', gap: '6px', justifyContent: 'center', flexWrap: 'wrap' }}>
                          <button
                            type="button"
                            className="btn-secondary"
                            style={{ padding: '6px 10px', fontSize: '0.78rem' }}
                            onClick={() => handleSeleccionarEditar(p)}
                          >
                            ✏️ Editar
                          </button>
                          <button
                            type="button"
                            className="btn-secondary"
                            style={{ padding: '6px 10px', fontSize: '0.78rem' }}
                            onClick={() => setProductoParaFoto(p)}
                          >
                            📸 Subir Foto
                          </button>
                          <button
                            type="button"
                            onClick={() => handleEliminarProducto(p)}
                            style={{ background: '#fee2e2', color: '#991b1b', border: '1px solid #fecaca', padding: '6px 10px', borderRadius: '8px', cursor: 'pointer', fontSize: '0.78rem', fontWeight: 600 }}
                          >
                            🗑️ Eliminar
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* Modal Seguro de Subida de Imagen */}
          {productoParaFoto && (
            <SubirImagenModal
              producto={productoParaFoto}
              isOpen={Boolean(productoParaFoto)}
              onClose={() => setProductoParaFoto(null)}
              onUploadSuccess={handleUploadSuccess}
            />
          )}
        </section>
      )}

      {tabActiva === 'pedidos' && (
        <section>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <h3 style={{ fontSize: '1.2rem', color: 'var(--choco-dark)' }}>
              Pedidos de Clientes ({pedidos.length})
            </h3>
            <button type="button" className="btn-secondary" onClick={cargarPedidos} disabled={loadingPedidos} style={{ padding: '6px 14px', fontSize: '0.85rem' }}>
              🔄 Actualizar
            </button>
          </div>

          {loadingPedidos ? (
            <div style={{ textAlign: 'center', padding: '40px' }}>Cargando pedidos...</div>
          ) : pedidos.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-muted)' }}>
              Aún no hay pedidos registrados en el sistema.
            </div>
          ) : (
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.88rem' }}>
                <thead>
                  <tr style={{ background: '#f8fafc', borderBottom: '2px solid #e2e8f0', textAlign: 'left' }}>
                    <th style={{ padding: '12px' }}>ID</th>
                    <th style={{ padding: '12px' }}>Cliente</th>
                    <th style={{ padding: '12px' }}>Fecha</th>
                    <th style={{ padding: '12px' }}>Ítems</th>
                    <th style={{ padding: '12px' }}>Total</th>
                    <th style={{ padding: '12px' }}>Estado</th>
                  </tr>
                </thead>
                <tbody>
                  {pedidos.map((pedido) => {
                    const badge = colorEstado(pedido.estado);
                    const enProceso = actualizandoPedidoId === pedido.id;
                    return (
                      <tr key={pedido.id} style={{ borderBottom: '1px solid #f1f5f9', verticalAlign: 'top' }}>
                        <td style={{ padding: '12px', fontWeight: 700 }}>#{pedido.id}</td>
                        <td style={{ padding: '12px' }}>
                          <strong>{pedido.usuario?.nombre || `Usuario #${pedido.usuario_id}`}</strong>
                          {pedido.usuario?.email && (
                            <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>{pedido.usuario.email}</div>
                          )}
                        </td>
                        <td style={{ padding: '12px', whiteSpace: 'nowrap' }}>
                          {new Date(pedido.fecha_creacion).toLocaleString('es-AR')}
                        </td>
                        <td style={{ padding: '12px' }}>
                          <ul style={{ margin: 0, paddingLeft: '16px' }}>
                            {(pedido.items || []).map((item) => (
                              <li key={item.id}>
                                {item.producto?.nombre || `Producto #${item.producto_id}`} x{item.cantidad} ($
                                {Number(item.precio_unitario).toLocaleString('es-AR')})
                              </li>
                            ))}
                          </ul>
                        </td>
                        <td style={{ padding: '12px', fontWeight: 800 }}>
                          ${Number(pedido.total).toLocaleString('es-AR')}
                        </td>
                        <td style={{ padding: '12px' }}>
                          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                            <span style={{ display: 'inline-block', width: 'fit-content', padding: '4px 10px', borderRadius: '999px', fontSize: '0.78rem', fontWeight: 700, textTransform: 'uppercase', background: badge.bg, color: badge.color, border: `1px solid ${badge.border}` }}>
                              {pedido.estado}
                            </span>
                            <select
                              aria-label={`Estado del pedido ${pedido.id}`}
                              className="form-control"
                              style={{ padding: '6px 8px', fontSize: '0.82rem', minWidth: '175px' }}
                              value={pedido.estado}
                              disabled={enProceso}
                              onChange={(e) => handleCambiarEstadoPedido(pedido.id, e.target.value)}
                            >
                              {ESTADOS_PEDIDO.map((estadoOp) => (
                                <option key={estadoOp} value={estadoOp}>
                                  {estadoOp}
                                </option>
                              ))}
                            </select>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
