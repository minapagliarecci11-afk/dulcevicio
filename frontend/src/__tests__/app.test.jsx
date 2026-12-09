import React from 'react';
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';

import { CarritoProvider, useCarrito } from '../context/CarritoContext';
import { AuthProvider } from '../context/AuthContext';
import { Register } from '../pages/Register';
import { Arrepentimiento } from '../pages/Arrepentimiento';
import { Checkout } from '../pages/Checkout';
import { AdminProductos } from '../pages/AdminProductos';
import { Login } from '../pages/Login';
import { Navbar } from '../components/Navbar';
import { getToken, setTokens, clearTokens } from '../services/api';

function TestCarritoHarness() {
  const { items, cantidadTotal, total, agregarItem, actualizarCantidad, eliminarItem } = useCarrito();
  return (
    <div>
      <span data-testid="cantidad-total">{cantidadTotal}</span>
      <span data-testid="total-carrito">{total}</span>
      <span data-testid="items-count">{items.length}</span>
      <button
        onClick={() =>
          agregarItem({ id: 1, nombre: 'Tiramisú', precio_final: 4500, imagen_url: '/demo/tiramisu.jpg', stock: 10 })
        }
      >
        Agregar Tiramisú
      </button>
      <button
        onClick={() =>
          agregarItem({ id: 2, nombre: 'Brownie', precio_final: 3000, imagen_url: '/demo/brownie.jpg', stock: 10 })
        }
      >
        Agregar Brownie
      </button>
      <button onClick={() => actualizarCantidad(1, -1)}>Restar Tiramisú</button>
      <button onClick={() => eliminarItem(2)}>Eliminar Brownie</button>
    </div>
  );
}

describe('Dulce Vicio Frontend Suite', () => {
  beforeEach(() => {
    localStorage.clear();
    clearTokens();
    vi.restoreAllMocks();
    Object.defineProperty(window.navigator, 'onLine', {
      configurable: true,
      value: true,
    });
  });

  it('1. Suma de cantidades en el carrito funciona correctamente', () => {
    render(
      <CarritoProvider>
        <TestCarritoHarness />
      </CarritoProvider>
    );

    fireEvent.click(screen.getByText('Agregar Tiramisú'));
    fireEvent.click(screen.getByText('Agregar Tiramisú'));
    fireEvent.click(screen.getByText('Agregar Brownie'));

    expect(screen.getByTestId('cantidad-total')).toHaveTextContent('3');
    expect(screen.getByTestId('items-count')).toHaveTextContent('2');
  });

  it('2. Cálculo del total del carrito y actualización al restar/eliminar', () => {
    render(
      <CarritoProvider>
        <TestCarritoHarness />
      </CarritoProvider>
    );

    fireEvent.click(screen.getByText('Agregar Tiramisú'));
    fireEvent.click(screen.getByText('Agregar Tiramisú'));
    fireEvent.click(screen.getByText('Agregar Brownie'));
    expect(screen.getByTestId('total-carrito')).toHaveTextContent('12000');

    fireEvent.click(screen.getByText('Restar Tiramisú'));
    expect(screen.getByTestId('total-carrito')).toHaveTextContent('7500');

    fireEvent.click(screen.getByText('Eliminar Brownie'));
    expect(screen.getByTestId('total-carrito')).toHaveTextContent('4500');
  });

  it('3. Persistencia del carrito en localStorage entre montajes', () => {
    const { unmount } = render(
      <CarritoProvider>
        <TestCarritoHarness />
      </CarritoProvider>
    );

    fireEvent.click(screen.getByText('Agregar Tiramisú'));
    fireEvent.click(screen.getByText('Agregar Brownie'));

    const guardado = JSON.parse(localStorage.getItem('dulce_vicio_cart_react_v1'));
    expect(guardado).toHaveLength(2);
    expect(guardado[0].nombre).toBe('Tiramisú');

    unmount();

    render(
      <CarritoProvider>
        <TestCarritoHarness />
      </CarritoProvider>
    );

    expect(screen.getByTestId('cantidad-total')).toHaveTextContent('2');
    expect(screen.getByTestId('total-carrito')).toHaveTextContent('7500');
  });

  it('4. Registro muestra checkbox de consentimiento Ley 25.326 sin pre-marcar', () => {
    render(
      <MemoryRouter>
        <AuthProvider>
          <Register />
        </AuthProvider>
      </MemoryRouter>
    );

    const checkbox = screen.getByRole('checkbox');
    const submitBtn = screen.getByRole('button', { name: /Crear Mi Cuenta/i });

    expect(checkbox).not.toBeChecked();
    expect(submitBtn).toBeDisabled();

    fireEvent.click(checkbox);
    expect(checkbox).toBeChecked();
    expect(submitBtn).toBeEnabled();
  });

  it('5. Detección offline deshabilita confirmación de compra y muestra aviso', async () => {
    setTokens('fake-access-token', 'fake-refresh-token');
    localStorage.setItem(
      'dulce_vicio_cart_react_v1',
      JSON.stringify([{ id: 1, nombre: 'Tiramisú', precio_final: 4500, cantidad: 1 }])
    );

    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      headers: new Headers(),
      json: async () => ({
        id: 10,
        nombre: 'Sofía Cliente',
        email: 'sofia@dulcevicio.com',
        telefono: '1155550000',
        rol: 'cliente',
        activo: true,
        acepto_tratamiento: true,
      }),
    });

    Object.defineProperty(window.navigator, 'onLine', {
      configurable: true,
      value: false,
    });

    render(
      <MemoryRouter>
        <AuthProvider>
          <CarritoProvider>
            <Checkout />
          </CarritoProvider>
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Podés mirar el catálogo, pero para comprar necesitás internet/i)).toBeInTheDocument();
    });

    const confirmarBtn = screen.getByRole('button', { name: /Confirmar Pedido Transaccional/i });
    expect(confirmarBtn).toBeDisabled();

    act(() => {
      Object.defineProperty(window.navigator, 'onLine', { configurable: true, value: true });
      window.dispatchEvent(new Event('online'));
    });

    expect(confirmarBtn).toBeEnabled();
  });

  it('6. Botón de arrepentimiento funciona sin sesión iniciada y muestra código', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 201,
      headers: new Headers(),
      json: async () => ({
        codigo: 'ARR-20261201-ABCD1234',
        codigo_tramite: 'ARR-20261201-ABCD1234',
        pedido_id: 42,
      }),
    });

    render(
      <MemoryRouter>
        <AuthProvider>
          <Arrepentimiento />
        </AuthProvider>
      </MemoryRouter>
    );

    fireEvent.change(screen.getByLabelText(/Número de Pedido Oficial/i), { target: { value: '42' } });
    fireEvent.change(screen.getByLabelText(/Correo Electrónico de Notificación/i), {
      target: { value: 'comprador@dulcevicio.com' },
    });

    fireEvent.click(screen.getByRole('button', { name: /Confirmar Arrepentimiento de Compra/i }));

    await waitFor(() => {
      expect(screen.getByText('ARR-20261201-ABCD1234')).toBeInTheDocument();
    });

    expect(global.fetch).toHaveBeenCalledTimes(1);
    const [, options] = global.fetch.mock.calls[0];
    expect(options.headers.Authorization).toBeUndefined();
  });

  it('7. Navbar muestra enlace Panel Admin solo para rol admin', async () => {
    setTokens('admin-token', 'admin-refresh');
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      headers: new Headers(),
      json: async () => ({
        id: 1,
        nombre: 'Admin Dulce Vicio',
        email: 'admin@dulcevicio.com',
        rol: 'admin',
        activo: true,
        acepto_tratamiento: true,
      }),
    });

    render(
      <MemoryRouter>
        <AuthProvider>
          <CarritoProvider>
            <Navbar onOpenCart={() => {}} />
          </CarritoProvider>
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Panel Admin/i)).toBeInTheDocument();
    });
  });

  it('8. AdminProductos elimina lógicamente un producto y actualiza el catálogo activo', async () => {
    setTokens('admin-token', 'admin-refresh');
    vi.spyOn(window, 'confirm').mockReturnValue(true);

    let productosDb = [
      {
        id: 1,
        nombre: 'Tiramisú',
        precio_final: 4500,
        cuotas_cantidad: 3,
        cuotas_valor: 1500,
        garantia_meses: 1,
        stock: 20,
        categoria: 'Postres Fríos',
        imagen_url: '/demo/tiramisu.jpg',
      },
    ];

    global.fetch = vi.fn().mockImplementation(async (url, options = {}) => {
      if (url.includes('/productos/1') && options.method === 'DELETE') {
        productosDb = [];
        return { ok: true, status: 204, headers: new Headers() };
      }
      return {
        ok: true,
        status: 200,
        headers: new Headers(),
        json: async () => productosDb,
      };
    });

    render(<AdminProductos />);

    await waitFor(() => {
      expect(screen.getByText('Tiramisú')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /Eliminar/i }));

    await waitFor(() => {
      expect(screen.getByText(/Producto 'Tiramisú' eliminado del catálogo\./i)).toBeInTheDocument();
    });
    expect(screen.queryByText('Tiramisú')).not.toBeInTheDocument();
  });

  it('9. Login con 401 muestra "Correo o contraseña incorrectos" y sesión inválida limpia localStorage', async () => {
    setTokens('token-viejo-invalido', 'refresh-viejo-invalido');

    global.fetch = vi.fn().mockImplementation(async (url) => {
      if (url.includes('/auth/me') || url.includes('/auth/refresh')) {
        return {
          ok: false,
          status: 401,
          headers: new Headers(),
          json: async () => ({ detail: 'No autorizado' }),
        };
      }
      if (url.includes('/auth/login')) {
        return {
          ok: false,
          status: 401,
          headers: new Headers(),
          json: async () => ({ detail: 'Credenciales incorrectas' }),
        };
      }
      return { ok: true, status: 200, headers: new Headers(), json: async () => ({}) };
    });

    render(
      <MemoryRouter>
        <AuthProvider>
          <Login />
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(getToken()).toBeNull();
    });

    fireEvent.change(screen.getByLabelText(/Correo Electrónico/i), {
      target: { value: 'alguien@dulcevicio.com' },
    });
    fireEvent.change(screen.getByLabelText(/Contraseña/i), {
      target: { value: 'clave-mala' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Iniciar Sesión/i }));

    await waitFor(() => {
      expect(screen.getByText(/Correo o contraseña incorrectos/i)).toBeInTheDocument();
    });
    expect(screen.queryByText(/sesión ha expirado/i)).not.toBeInTheDocument();
  });
});
