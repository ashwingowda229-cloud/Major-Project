import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { Upload, Database, CheckCircle, FileText, AlertCircle } from 'lucide-react';

export default function DatasetManagement() {
  const [datasets, setDatasets] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [uploadMessage, setUploadMessage] = useState(null);
  const [selectedFile, setSelectedFile] = useState(null);

  useEffect(() => {
    loadDatasets();
  }, []);

  async function loadDatasets() {
    try {
      const res = await api.getDatasets();
      setDatasets(res.data.datasets || []);
    } catch (err) {
      console.error('Failed to load datasets:', err);
    }
  }

  async function handleUpload(e) {
    e.preventDefault();
    if (!selectedFile) return;

    const formData = new FormData();
    formData.append('file', selectedFile);
    setUploading(true);
    setUploadMessage(null);

    try {
      const res = await api.uploadDataset(formData);
      setUploadMessage({ type: 'success', text: `Uploaded ${res.data.filename} (${res.data.rows} rows, ${res.data.columns} cols).` });
      setSelectedFile(null);
      loadDatasets();
    } catch (err) {
      setUploadMessage({ type: 'error', text: err.response?.data?.detail || 'Failed to upload dataset.' });
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="page-content">
      <div className="page-header">
        <h2 className="page-title">Dataset Management & Catalogs</h2>
        <p className="page-subtitle">
          Manage raw and processed traffic data tables. Primary real dataset: UCI Metro Interstate Traffic Volume Dataset.
        </p>
      </div>

      <div className="callout callout-info">
        <strong>Dataset Governance Note:</strong> To adhere to transportation engineering standards, highway volume prediction and intersection signal simulation are maintained as separate, distinctly labelled analytical datasets.
      </div>

      {/* Upload Box */}
      <div className="card" style={{ marginBottom: '24px' }}>
        <div className="card-title">Upload Custom Traffic CSV Dataset</div>
        <form onSubmit={handleUpload} style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
          <input
            type="file"
            accept=".csv"
            onChange={(e) => setSelectedFile(e.target.files[0])}
            style={{ fontSize: '13px' }}
          />
          <button type="submit" className="btn btn-primary" disabled={!selectedFile || uploading}>
            <Upload size={14} />
            <span>{uploading ? 'Uploading...' : 'Upload Dataset'}</span>
          </button>
        </form>
        {uploadMessage && (
          <div style={{ marginTop: '12px', fontSize: '13px', color: uploadMessage.type === 'success' ? '#16a34a' : '#dc2626' }}>
            {uploadMessage.text}
          </div>
        )}
      </div>

      {/* Datasets Table */}
      <div className="card">
        <div className="card-title">Active System Datasets</div>
        <table className="data-table">
          <thead>
            <tr>
              <th>Dataset File</th>
              <th>Dataset Category</th>
              <th>Row Count</th>
              <th>Columns</th>
              <th>Status</th>
              <th>Description</th>
            </tr>
          </thead>
          <tbody>
            {datasets.map((d) => (
              <tr key={d.id}>
                <td style={{ fontWeight: 600 }}>{d.filename}</td>
                <td>{d.type}</td>
                <td>{d.row_count ? d.row_count.toLocaleString() : 'Loading...'}</td>
                <td>{d.col_count}</td>
                <td>
                  <span className="badge badge-low">{d.status}</span>
                </td>
                <td style={{ fontSize: '12px', color: '#64748b' }}>{d.description}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
