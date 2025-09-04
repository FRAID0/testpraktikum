import React from "react";
import { Routes, Route, Link } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import References from "./components/References";
import DeviationsList from "./components/DeviationsList";
import RefsTable from "./components/RefsTable";
import Dashboard from "./components/Dashboard";

// Crée une instance de QueryClient
const queryClient = new QueryClient();

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <div className="p-6 font-sans">

        <header className="flex justify-between items-center mb-6">
          <h1 className="text-2xl font-bold">IIoT Reference Manager</h1>
          <nav className="space-x-4">
            <Link to="/" className="text-indigo-600">Dashboard</Link>
            <Link to="/refs" className="text-indigo-600">Références</Link>
            <Link to="/deviations" className="text-indigo-600">Déviations</Link>
          </nav>
        </header>

        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/refs" element={<RefsTable />} />
          <Route path="/deviations" element={<DeviationsList threshold={2} />} />
        </Routes>
      </div>
    </QueryClientProvider>
  );
}
