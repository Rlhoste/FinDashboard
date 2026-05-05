#!/usr/bin/env python3
from __future__ import annotations

import argparse
import calendar
import json
import math
import sqlite3
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path


VALID_COLUMNS = {"open", "high", "low", "close", "adj_close", "volume"}


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>__TITLE__</title>
  <script src="https://unpkg.com/lightweight-charts@4.2.3/dist/lightweight-charts.standalone.production.js"></script>
  <style>
    :root {
      color-scheme: dark;
      --bg: #0b1220;
      --panel: #111a2e;
      --panel-2: #17233d;
      --line: #4f8cff;
      --line-fill-top: rgba(79, 140, 255, 0.35);
      --line-fill-bottom: rgba(79, 140, 255, 0.04);
      --text: #e6eefc;
      --muted: #8ea2c9;
      --border: #22314f;
      --accent: #70e1b5;
      --button: #15203a;
      --button-hover: #1b2b4d;
      --button-active: #2856d8;
    }

    * {
      box-sizing: border-box;
    }

    body {
      margin: 0;
      min-height: 100vh;
      font-family: Inter, Segoe UI, Roboto, sans-serif;
      background:
        radial-gradient(circle at top left, rgba(40, 86, 216, 0.2), transparent 28%),
        linear-gradient(180deg, #0a1020 0%, #09111c 100%);
      color: var(--text);
    }

    .shell {
      width: min(1400px, calc(100vw - 32px));
      margin: 16px auto;
      padding: 16px;
      background: rgba(10, 17, 30, 0.9);
      border: 1px solid rgba(255, 255, 255, 0.06);
      border-radius: 18px;
      backdrop-filter: blur(14px);
      box-shadow: 0 24px 80px rgba(0, 0, 0, 0.35);
    }

    .topbar {
      display: flex;
      justify-content: space-between;
      gap: 16px;
      flex-wrap: wrap;
      align-items: flex-start;
      margin-bottom: 14px;
    }

    .headline h1 {
      margin: 0;
      font-size: clamp(20px, 2.1vw, 30px);
      line-height: 1.15;
      font-weight: 700;
      letter-spacing: -0.03em;
    }

    .headline p {
      margin: 6px 0 0;
      color: var(--muted);
      font-size: 14px;
    }

    .summary {
      display: flex;
      gap: 14px;
      flex-wrap: wrap;
      align-items: stretch;
    }

    .stat {
      min-width: 150px;
      padding: 12px 14px;
      background: linear-gradient(180deg, rgba(255,255,255,0.04), rgba(255,255,255,0.02));
      border: 1px solid var(--border);
      border-radius: 14px;
    }

    .stat-label {
      color: var(--muted);
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
    }

    .stat-value {
      margin-top: 8px;
      font-size: 22px;
      font-weight: 700;
    }

    .controls {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
      margin-bottom: 12px;
    }

    .layout {
      display: grid;
      grid-template-columns: minmax(0, 1fr) 320px;
      gap: 12px;
      align-items: start;
    }

    .control-group {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      align-items: center;
    }

    .control-label {
      color: var(--muted);
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      margin-right: 2px;
    }

    button {
      appearance: none;
      border: 1px solid var(--border);
      background: var(--button);
      color: var(--text);
      border-radius: 999px;
      padding: 8px 12px;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      transition: background 120ms ease, border-color 120ms ease, transform 120ms ease;
    }

    button:hover {
      background: var(--button-hover);
      border-color: #355289;
    }

    button.active {
      background: var(--button-active);
      border-color: #4f8cff;
      color: white;
    }

    #chart-card {
      position: relative;
      background: linear-gradient(180deg, rgba(20, 31, 54, 0.88), rgba(13, 23, 42, 0.96));
      border: 1px solid var(--border);
      border-radius: 18px;
      overflow: hidden;
      min-height: 720px;
      display: grid;
      grid-template-rows: minmax(0, 1fr) 160px;
    }

    #chart {
      width: 100%;
      height: 100%;
      min-height: 0;
    }

    #volume-chart {
      width: 100%;
      height: 160px;
      border-top: 1px solid rgba(255, 255, 255, 0.06);
    }

    .volume-label {
      position: absolute;
      left: 14px;
      bottom: 138px;
      z-index: 5;
      padding: 4px 8px;
      border-radius: 999px;
      background: rgba(7, 12, 22, 0.72);
      border: 1px solid rgba(255, 255, 255, 0.08);
      color: var(--muted);
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      pointer-events: none;
    }

    .selector-card {
      padding: 14px;
      background: linear-gradient(180deg, rgba(20, 31, 54, 0.88), rgba(13, 23, 42, 0.96));
      border: 1px solid var(--border);
      border-radius: 18px;
      height: 560px;
      display: flex;
      flex-direction: column;
      gap: 12px;
      overflow: hidden;
    }

    .selector-top {
      display: flex;
      justify-content: space-between;
      gap: 10px;
      align-items: center;
      flex-wrap: wrap;
    }

    .selector-card h2 {
      margin: 0;
      font-size: 18px;
    }

    .selector-card p {
      margin: 0;
      color: var(--muted);
      font-size: 13px;
    }

    .selector-actions {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
    }

    .selector-actions button {
      padding: 6px 10px;
      font-size: 12px;
    }

    .selector-search {
      width: 100%;
      border: 1px solid var(--border);
      border-radius: 12px;
      background: rgba(255, 255, 255, 0.03);
      color: var(--text);
      padding: 10px 12px;
      font-size: 14px;
      outline: none;
    }

    .selector-search::placeholder {
      color: var(--muted);
    }

    .ticker-count {
      color: var(--muted);
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
    }

    .list-section {
      display: grid;
      gap: 8px;
    }

    .list-header {
      color: var(--muted);
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
    }

    .saved-list {
      width: 100%;
      text-align: left;
      border-radius: 12px;
      padding: 10px 12px;
      display: flex;
      justify-content: space-between;
      gap: 10px;
      align-items: center;
    }

    .saved-list-meta {
      color: var(--muted);
      font-size: 12px;
      white-space: nowrap;
    }

    .ticker-list {
      display: grid;
      gap: 8px;
      overflow: auto;
      min-height: 0;
      padding-right: 4px;
    }

    .ticker-item {
      display: grid;
      grid-template-columns: 20px minmax(0, 1fr);
      gap: 10px;
      align-items: start;
      padding: 10px 12px;
      background: rgba(255, 255, 255, 0.03);
      border: 1px solid rgba(255, 255, 255, 0.05);
      border-radius: 12px;
      cursor: pointer;
    }

    .ticker-item input {
      margin-top: 2px;
    }

    .ticker-symbol {
      font-weight: 700;
    }

    .ticker-company {
      margin-top: 2px;
      color: var(--muted);
      font-size: 12px;
    }

    .legend {
      position: absolute;
      top: 14px;
      left: 14px;
      z-index: 5;
      pointer-events: none;
      padding: 12px 14px;
      border-radius: 14px;
      background: rgba(7, 12, 22, 0.85);
      border: 1px solid rgba(255, 255, 255, 0.08);
      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.28);
    }

    .legend-date {
      color: var(--muted);
      font-size: 12px;
      margin-bottom: 4px;
    }

    .legend-value {
      font-size: 28px;
      font-weight: 700;
      letter-spacing: -0.03em;
    }

    .legend-meta {
      margin-top: 4px;
      font-size: 12px;
      color: var(--accent);
    }

    .footer {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
      padding-top: 12px;
      color: var(--muted);
      font-size: 13px;
    }

    .performers {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px;
      margin-top: 12px;
    }

    .country-card {
      margin-top: 12px;
      padding: 14px;
      background: linear-gradient(180deg, rgba(20, 31, 54, 0.88), rgba(13, 23, 42, 0.96));
      border: 1px solid var(--border);
      border-radius: 18px;
    }

    .country-card h2 {
      margin: 0 0 4px;
      font-size: 18px;
    }

    .country-card p {
      margin: 0 0 12px;
      color: var(--muted);
      font-size: 13px;
    }

    .country-layout {
      display: grid;
      grid-template-columns: 280px minmax(0, 1fr);
      gap: 16px;
      align-items: center;
    }

    .country-chart-wrap {
      display: flex;
      align-items: center;
      justify-content: center;
      min-height: 260px;
    }

    .country-empty {
      color: var(--muted);
      font-size: 14px;
    }

    .country-svg {
      width: 240px;
      height: 240px;
      overflow: visible;
    }

    .country-center-label {
      font-size: 28px;
      font-weight: 700;
      fill: var(--text);
      text-anchor: middle;
      dominant-baseline: middle;
    }

    .country-center-subtitle {
      font-size: 12px;
      fill: var(--muted);
      text-anchor: middle;
    }

    .country-legend {
      display: grid;
      gap: 8px;
      align-content: start;
      max-height: 260px;
      overflow: auto;
      padding-right: 4px;
    }

    .country-row {
      display: grid;
      grid-template-columns: 14px minmax(0, 1fr) auto auto;
      gap: 10px;
      align-items: center;
      padding: 8px 10px;
      background: rgba(255, 255, 255, 0.03);
      border: 1px solid rgba(255, 255, 255, 0.05);
      border-radius: 12px;
      font-size: 13px;
    }

    .country-swatch {
      width: 12px;
      height: 12px;
      border-radius: 999px;
    }

    .country-name {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .country-count,
    .country-share {
      color: var(--muted);
      font-variant-numeric: tabular-nums;
    }

    .performer-card {
      padding: 14px;
      background: linear-gradient(180deg, rgba(20, 31, 54, 0.88), rgba(13, 23, 42, 0.96));
      border: 1px solid var(--border);
      border-radius: 18px;
    }

    .performer-card h2 {
      margin: 0 0 4px;
      font-size: 18px;
    }

    .performer-card p {
      margin: 0 0 12px;
      color: var(--muted);
      font-size: 13px;
    }

    .performer-list {
      display: grid;
      gap: 10px;
    }

    .performer-row {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      gap: 12px;
      align-items: center;
      padding: 10px 12px;
      background: rgba(255, 255, 255, 0.03);
      border: 1px solid rgba(255, 255, 255, 0.05);
      border-radius: 12px;
    }

    .performer-symbol {
      font-weight: 700;
      letter-spacing: 0.01em;
    }

    .performer-company {
      margin-top: 2px;
      color: var(--muted);
      font-size: 12px;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .performer-meta {
      margin-top: 2px;
      color: var(--muted);
      font-size: 12px;
    }

    .performer-return {
      font-weight: 700;
      font-variant-numeric: tabular-nums;
    }

    .performer-return.positive {
      color: #70e1b5;
    }

    .performer-return.negative {
      color: #ff7b9c;
    }

    @media (max-width: 900px) {
      .shell {
        width: calc(100vw - 16px);
        margin: 8px auto;
        padding: 10px;
      }

      #chart-card,
      #chart {
        min-height: 520px;
      }

      #chart-card {
        grid-template-rows: minmax(0, 1fr) 120px;
      }

      #volume-chart {
        height: 120px;
      }

      .volume-label {
        bottom: 104px;
      }

      .legend-value {
        font-size: 22px;
      }

      .performers {
        grid-template-columns: 1fr;
      }

      .country-layout {
        grid-template-columns: 1fr;
      }

      .country-chart-wrap {
        min-height: 220px;
      }

      .country-legend {
        max-height: none;
      }

      .layout {
        grid-template-columns: 1fr;
      }

      .selector-card {
        height: 360px;
      }
    }
  </style>
</head>
<body>
  <div class="shell">
    <div class="topbar">
      <div class="headline">
        <h1>__TITLE__</h1>
        <p>Average __COLUMN_LABEL__ across all available instruments. Built with TradingView Lightweight Charts.</p>
      </div>
      <div class="summary">
        <div class="stat">
          <div class="stat-label">Series</div>
          <div class="stat-value" id="series-name">Daily</div>
        </div>
        <div class="stat">
          <div class="stat-label">Last Value</div>
          <div class="stat-value" id="last-value">-</div>
        </div>
        <div class="stat">
          <div class="stat-label">Coverage</div>
          <div class="stat-value" id="coverage-value">-</div>
        </div>
        <div class="stat">
          <div class="stat-label">Next 5Y Reg.</div>
          <div class="stat-value" id="projection-value">-</div>
        </div>
      </div>
    </div>

    <div class="layout">
      <div>
        <div class="controls">
          <div class="control-group" id="mode-controls">
            <span class="control-label">Calculation</span>
          </div>
          <div class="control-group" id="scale-controls">
            <span class="control-label">Scale</span>
          </div>
          <div class="control-group" id="interval-controls">
            <span class="control-label">Aggregation</span>
          </div>
          <div class="control-group" id="range-controls">
            <span class="control-label">Range</span>
          </div>
        </div>

        <div id="chart-card">
          <div class="legend">
            <div class="legend-date" id="legend-date">-</div>
            <div class="legend-value" id="legend-value">-</div>
            <div class="legend-meta" id="legend-meta">-</div>
          </div>
          <div class="volume-label">Volume</div>
          <div id="chart"></div>
          <div id="volume-chart"></div>
        </div>
      </div>

      <aside class="selector-card">
        <div class="selector-top">
          <div>
            <h2>Universe</h2>
            <p>Uncheck tickers to remove them from the average.</p>
          </div>
          <div class="selector-actions">
            <button id="select-all" type="button">All</button>
            <button id="clear-all" type="button">None</button>
          </div>
        </div>
        <div class="list-section">
          <div class="list-header">Lists</div>
          <div class="selector-actions">
            <button id="save-list" type="button">Save Current</button>
            <button id="delete-list" type="button">Delete Current</button>
          </div>
          <div id="saved-lists"></div>
        </div>
        <input id="ticker-search" class="selector-search" type="search" placeholder="Search ticker or company">
        <div class="ticker-count" id="ticker-count">-</div>
        <div class="ticker-list" id="ticker-list"></div>
      </aside>
    </div>

    <div class="footer">
      <div id="footer-left">Ready</div>
      <div id="footer-right">__FOOTER_TEXT__</div>
    </div>

    <div class="performers">
      <section class="performer-card">
        <h2>Top 20% Performers</h2>
        <p>Best total return over the available filtered history.</p>
        <div class="performer-list">__TOP_PERFORMERS_HTML__</div>
      </section>
      <section class="performer-card">
        <h2>Bottom 20% Performers</h2>
        <p>Weakest total return over the available filtered history.</p>
        <div class="performer-list">__BOTTOM_PERFORMERS_HTML__</div>
      </section>
    </div>

    <section class="country-card">
      <h2>Country Composition</h2>
      <p>Current selected tickers grouped by country.</p>
      <div class="country-layout">
        <div class="country-chart-wrap" id="country-chart-wrap"></div>
        <div class="country-legend" id="country-legend"></div>
      </div>
    </section>
  </div>

  <script>
    const baseDatasets = __DATASETS_JSON__;
    const instruments = __INSTRUMENTS_JSON__;
    let savedLists = __LISTS_JSON__;
    const metadata = __METADATA_JSON__;
    const modeOptions = [
      { key: 'raw', label: 'Normal' },
      { key: 'equal_weight', label: 'Equal Weight' },
      { key: 'market_cap', label: 'Market Cap' },
    ];
    const scaleOptions = [
      { key: 'linear', label: 'Linear' },
      { key: 'log', label: 'Log' },
    ];
    const intervalOptions = [
      { key: 'daily', label: '1D' },
      { key: 'weekly', label: '1W' },
      { key: 'monthly', label: '1M' },
      { key: 'yearly', label: '1Y' },
    ];
    const rangeOptions = ['1W', '1M', '3M', '6M', 'YTD', '1Y', '5Y', 'All'];

    let activeMode = 'raw';
    let activeScale = 'linear';
    let activeInterval = 'daily';
    let activeRange = 'All';
    let activeListName = 'All-resilience';
    let currentDatasets = baseDatasets;
    let currentVolumeDatasets = { daily: [], weekly: [], monthly: [], yearly: [] };

    const selectedSymbols = new Set(Object.keys(instruments));
    const sortedSymbols = Object.keys(instruments).sort();

    const chartContainer = document.getElementById('chart');
    const volumeChartContainer = document.getElementById('volume-chart');
    const legendDate = document.getElementById('legend-date');
    const legendValue = document.getElementById('legend-value');
    const legendMeta = document.getElementById('legend-meta');
    const seriesName = document.getElementById('series-name');
    const lastValue = document.getElementById('last-value');
    const coverageValue = document.getElementById('coverage-value');
    const projectionValue = document.getElementById('projection-value');
    const footerLeft = document.getElementById('footer-left');
    const savedListsContainer = document.getElementById('saved-lists');
    const saveListButton = document.getElementById('save-list');
    const deleteListButton = document.getElementById('delete-list');
    const tickerCount = document.getElementById('ticker-count');
    const tickerList = document.getElementById('ticker-list');
    const tickerSearch = document.getElementById('ticker-search');
    const countryChartWrap = document.getElementById('country-chart-wrap');
    const countryLegend = document.getElementById('country-legend');

    const countryColors = [
      '#4f8cff', '#70e1b5', '#ffb86b', '#ff7b9c', '#9b8cff', '#2dd4bf', '#facc15', '#fb7185',
      '#60a5fa', '#34d399', '#f97316', '#a78bfa', '#22c55e', '#f43f5e', '#38bdf8', '#eab308',
    ];

    const chart = LightweightCharts.createChart(chartContainer, {
      layout: {
        background: { color: '#10192d' },
        textColor: '#d6e2ff',
      },
      grid: {
        vertLines: { color: 'rgba(115, 139, 179, 0.12)' },
        horzLines: { color: 'rgba(115, 139, 179, 0.12)' },
      },
      crosshair: {
        mode: LightweightCharts.CrosshairMode.Normal,
        vertLine: {
          color: 'rgba(255,255,255,0.22)',
          labelBackgroundColor: '#214085',
        },
        horzLine: {
          color: 'rgba(255,255,255,0.14)',
          labelBackgroundColor: '#214085',
        },
      },
      rightPriceScale: {
        borderColor: 'rgba(115, 139, 179, 0.25)',
      },
      timeScale: {
        borderColor: 'rgba(115, 139, 179, 0.25)',
        timeVisible: true,
        secondsVisible: false,
      },
      localization: {
        priceFormatter: (value) => value.toLocaleString(undefined, {
          minimumFractionDigits: 2,
          maximumFractionDigits: 4,
        }),
      },
      handleScroll: {
        mouseWheel: true,
        pressedMouseMove: true,
        horzTouchDrag: true,
        vertTouchDrag: false,
      },
      handleScale: {
        axisPressedMouseMove: true,
        mouseWheel: true,
        pinch: true,
      },
    });

    const areaSeries = chart.addAreaSeries({
      lineColor: '#4f8cff',
      topColor: 'rgba(79, 140, 255, 0.34)',
      bottomColor: 'rgba(79, 140, 255, 0.02)',
      lineWidth: 2,
      priceLineColor: '#70e1b5',
      lastValueVisible: true,
      crosshairMarkerRadius: 5,
      crosshairMarkerBorderColor: '#4f8cff',
      crosshairMarkerBackgroundColor: '#10192d',
    });

    const regressionSeries = chart.addLineSeries({
      color: '#ffb86b',
      lineWidth: 2,
      lineStyle: LightweightCharts.LineStyle.Dashed,
      priceLineVisible: false,
      lastValueVisible: false,
      crosshairMarkerVisible: false,
    });

    const volumeChart = LightweightCharts.createChart(volumeChartContainer, {
      layout: {
        background: { color: '#10192d' },
        textColor: '#8ea2c9',
      },
      grid: {
        vertLines: { color: 'rgba(115, 139, 179, 0.08)' },
        horzLines: { color: 'rgba(115, 139, 179, 0.08)' },
      },
      rightPriceScale: {
        borderColor: 'rgba(115, 139, 179, 0.25)',
        scaleMargins: { top: 0.15, bottom: 0 },
      },
      timeScale: {
        borderColor: 'rgba(115, 139, 179, 0.25)',
        timeVisible: true,
        secondsVisible: false,
      },
      localization: {
        priceFormatter: (value) => value.toLocaleString(undefined, { maximumFractionDigits: 0 }),
      },
      handleScroll: {
        mouseWheel: false,
        pressedMouseMove: false,
        horzTouchDrag: false,
        vertTouchDrag: false,
      },
      handleScale: {
        axisPressedMouseMove: false,
        mouseWheel: false,
        pinch: false,
      },
      crosshair: {
        vertLine: { visible: false },
        horzLine: { visible: false },
      },
    });

    const volumeSeries = volumeChart.addHistogramSeries({
      color: 'rgba(112, 225, 181, 0.75)',
      priceFormat: { type: 'volume' },
      priceLineVisible: false,
      lastValueVisible: false,
    });

    function syncVolumeToPriceRange() {
      const logicalRange = chart.timeScale().getVisibleLogicalRange();
      if (!logicalRange || logicalRange.from == null || logicalRange.to == null) {
        return;
      }
      if (!currentVolumeDatasets[activeInterval] || !currentVolumeDatasets[activeInterval].length) {
        return;
      }
      volumeChart.timeScale().setVisibleLogicalRange(logicalRange);
    }

    function applyPriceScaleMode() {
      const mode = activeScale === 'log'
        ? LightweightCharts.PriceScaleMode.Logarithmic
        : LightweightCharts.PriceScaleMode.Normal;
      chart.applyOptions({
        rightPriceScale: {
          borderColor: 'rgba(115, 139, 179, 0.25)',
          mode,
        },
      });
    }

    function addYearsToUnix(time, years) {
      const value = new Date(time * 1000);
      value.setUTCFullYear(value.getUTCFullYear() + years);
      return Math.floor(value.getTime() / 1000);
    }

    function computeRegressionCoefficients(windowedData) {
      if (!windowedData || windowedData.length < 2) {
        return null;
      }

      const baseTime = windowedData[0].time;
      const secondsPerYear = 365.25 * 24 * 60 * 60;
      let sumX = 0;
      let sumY = 0;
      let sumXY = 0;
      let sumXX = 0;

      windowedData.forEach((point) => {
        const x = (point.time - baseTime) / secondsPerYear;
        const y = point.value;
        sumX += x;
        sumY += y;
        sumXY += x * y;
        sumXX += x * x;
      });

      const n = windowedData.length;
      const denominator = (n * sumXX) - (sumX * sumX);
      if (!Number.isFinite(denominator) || denominator === 0) {
        return null;
      }

      const slope = ((n * sumXY) - (sumX * sumY)) / denominator;
      const intercept = (sumY - (slope * sumX)) / n;
      return { baseTime, slope, intercept, secondsPerYear };
    }

    function computeRegression(data) {
      if (!data || data.length < 2) {
        return null;
      }

      const rollingSeries = [];
      for (let i = 0; i < data.length; i += 1) {
        const current = data[i];
        const cutoff = addYearsToUnix(current.time, -5);
        const windowedData = data.filter((point) => point.time >= cutoff && point.time <= current.time);
        const coefficients = computeRegressionCoefficients(windowedData);
        if (!coefficients) {
          continue;
        }
        const x = (current.time - coefficients.baseTime) / coefficients.secondsPerYear;
        const value = coefficients.intercept + (coefficients.slope * x);
        if (!Number.isFinite(value)) {
          continue;
        }
        rollingSeries.push({ time: current.time, value: Number(value.toFixed(6)) });
      }

      if (rollingSeries.length < 2) {
        return null;
      }

      const latestCutoff = addYearsToUnix(data[data.length - 1].time, -5);
      const latestWindow = data.filter((point) => point.time >= latestCutoff);
      const latestCoefficients = computeRegressionCoefficients(latestWindow);
      if (!latestCoefficients) {
        return { projectedValue: null, series: rollingSeries };
      }

      const projectedTime = addYearsToUnix(data[data.length - 1].time, 5);
      const projectedX = (projectedTime - latestCoefficients.baseTime) / latestCoefficients.secondsPerYear;
      const projectedValueRaw = latestCoefficients.intercept + (latestCoefficients.slope * projectedX);

      if (!Number.isFinite(projectedValueRaw)) {
        return { projectedValue: null, series: rollingSeries };
      }

      return {
        projectedValue: projectedValueRaw,
        series: rollingSeries,
      };
    }

    chart.timeScale().subscribeVisibleLogicalRangeChange(() => {
      syncVolumeToPriceRange();
    });

    function buildButtons(containerId, options, onClick, labelAccessor) {
      const container = document.getElementById(containerId);
      options.forEach((option) => {
        const button = document.createElement('button');
        button.textContent = labelAccessor(option);
        button.dataset.value = typeof option === 'string' ? option : option.key;
        button.addEventListener('click', () => onClick(option));
        container.appendChild(button);
      });
    }

    buildButtons('mode-controls', modeOptions, (option) => {
      activeMode = option.key;
      recomputeFromSelection();
    }, (option) => option.label);

    buildButtons('scale-controls', scaleOptions, (option) => {
      activeScale = option.key;
      applyPriceScaleMode();
      syncButtons();
    }, (option) => option.label);

    buildButtons('interval-controls', intervalOptions, (option) => {
      activeInterval = option.key;
      renderSeries();
    }, (option) => option.label);

    buildButtons('range-controls', rangeOptions, (option) => {
      activeRange = option;
      applyRange();
      syncButtons();
    }, (option) => option);

    function syncButtons() {
      savedListsContainer.querySelectorAll('button').forEach((button) => {
        button.classList.toggle('active', button.dataset.value === activeListName);
      });
      const activeList = savedLists.find((entry) => entry.name === activeListName);
      deleteListButton.disabled = !activeList || activeList.is_system;
      document.querySelectorAll('#mode-controls button').forEach((button) => {
        button.classList.toggle('active', button.dataset.value === activeMode);
      });
      document.querySelectorAll('#scale-controls button').forEach((button) => {
        button.classList.toggle('active', button.dataset.value === activeScale);
      });
      document.querySelectorAll('#interval-controls button').forEach((button) => {
        button.classList.toggle('active', button.dataset.value === activeInterval);
      });
      document.querySelectorAll('#range-controls button').forEach((button) => {
        button.classList.toggle('active', button.dataset.value === activeRange);
      });
    }

    function buildSavedLists() {
      savedListsContainer.innerHTML = '';
      savedLists
        .slice()
        .sort((left, right) => left.name.localeCompare(right.name))
        .forEach((entry) => {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'saved-list';
        button.dataset.value = entry.name;
        button.innerHTML = `
          <span>${entry.name}</span>
          <span class="saved-list-meta">${entry.members.length} tickers</span>
        `;
        button.addEventListener('click', () => {
          applySavedList(entry.name);
        });
        savedListsContainer.appendChild(button);
      });
      syncButtons();
    }

    async function saveCurrentSelectionAsList() {
      const name = window.prompt('New list name');
      if (!name) {
        return;
      }

      const trimmedName = name.trim();
      if (!trimmedName) {
        return;
      }

      const response = await fetch('/api/lists', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: trimmedName,
          members: Array.from(selectedSymbols).sort(),
        }),
      });

      if (!response.ok) {
        let message = 'Failed to save list';
        try {
          const payload = await response.json();
          if (payload.error) {
            message = payload.error;
          }
        } catch (error) {
          // ignore JSON parsing failures here
        }
        window.alert(message);
        return;
      }

      const saved = await response.json();
      const existingIndex = savedLists.findIndex((entry) => entry.name === saved.name);
      if (existingIndex >= 0) {
        savedLists[existingIndex] = saved;
      } else {
        savedLists.push(saved);
      }
      activeListName = saved.name;
      buildSavedLists();
      applySavedList(saved.name);
    }

    async function deleteCurrentList() {
      const activeList = savedLists.find((entry) => entry.name === activeListName);
      if (!activeList || activeList.is_system) {
        return;
      }

      const confirmed = window.confirm(`Delete list \"${activeList.name}\"?`);
      if (!confirmed) {
        return;
      }

      const response = await fetch(`/api/lists/${encodeURIComponent(activeList.name)}`, {
        method: 'DELETE',
      });

      if (!response.ok) {
        let message = 'Failed to delete list';
        try {
          const payload = await response.json();
          if (payload.error) {
            message = payload.error;
          }
        } catch (error) {
          // ignore JSON parsing failures here
        }
        window.alert(message);
        return;
      }

      savedLists = savedLists.filter((entry) => entry.name !== activeList.name);
      activeListName = 'All-resilience';
      buildSavedLists();
      applySavedList(activeListName);
    }

    function buildTickerList() {
      tickerList.innerHTML = '';
      sortedSymbols.forEach((symbol) => {
        const item = document.createElement('label');
        item.className = 'ticker-item';
        item.dataset.symbol = symbol;
        item.dataset.search = `${symbol} ${instruments[symbol].company}`.toLowerCase();

        const checkbox = document.createElement('input');
        checkbox.type = 'checkbox';
        checkbox.checked = true;
        checkbox.addEventListener('change', () => {
          activeListName = null;
          if (checkbox.checked) {
            selectedSymbols.add(symbol);
          } else {
            selectedSymbols.delete(symbol);
          }
          recomputeFromSelection();
        });

        const content = document.createElement('div');
        content.innerHTML = `
          <div class="ticker-symbol">${symbol}</div>
          <div class="ticker-company">${instruments[symbol].company}</div>
        `;

        item.appendChild(checkbox);
        item.appendChild(content);
        tickerList.appendChild(item);
      });
      updateTickerCount();
    }

    function applySavedList(listName) {
      const entry = savedLists.find((item) => item.name === listName);
      if (!entry) {
        return;
      }
      activeListName = listName;
      selectedSymbols.clear();
      entry.members.forEach((symbol) => {
        if (instruments[symbol]) {
          selectedSymbols.add(symbol);
        }
      });
      tickerList.querySelectorAll('.ticker-item').forEach((item) => {
        const checkbox = item.querySelector('input[type="checkbox"]');
        const symbol = item.dataset.symbol;
        checkbox.checked = selectedSymbols.has(symbol);
      });
      recomputeFromSelection();
    }

    function updateTickerCount() {
      const threshold = Math.max(1, Math.ceil(selectedSymbols.size * metadata.minValidRatio));
      tickerCount.textContent = `${selectedSymbols.size} selected | minimum ${threshold} required per day`;
    }

    function polarToCartesian(cx, cy, radius, angleInRadians) {
      return {
        x: cx + radius * Math.cos(angleInRadians),
        y: cy + radius * Math.sin(angleInRadians),
      };
    }

    function describeArc(cx, cy, radius, startAngle, endAngle) {
      const start = polarToCartesian(cx, cy, radius, endAngle);
      const end = polarToCartesian(cx, cy, radius, startAngle);
      const largeArcFlag = endAngle - startAngle > Math.PI ? '1' : '0';
      return `M ${start.x} ${start.y} A ${radius} ${radius} 0 ${largeArcFlag} 0 ${end.x} ${end.y}`;
    }

    function renderCountryComposition() {
      countryChartWrap.innerHTML = '';
      countryLegend.innerHTML = '';

      const counts = new Map();
      selectedSymbols.forEach((symbol) => {
        const country = instruments[symbol].country || 'Unknown';
        counts.set(country, (counts.get(country) || 0) + 1);
      });

      const entries = Array.from(counts.entries())
        .sort((left, right) => right[1] - left[1] || left[0].localeCompare(right[0]));

      if (!entries.length) {
        countryChartWrap.innerHTML = '<div class="country-empty">No tickers selected</div>';
        countryLegend.innerHTML = '<div class="country-empty">Nothing to display</div>';
        return;
      }

      const total = entries.reduce((sum, [, count]) => sum + count, 0);
      const svgParts = [
        '<svg class="country-svg" viewBox="0 0 240 240" aria-label="Country composition chart">',
        '<circle cx="120" cy="120" r="78" fill="none" stroke="rgba(255,255,255,0.06)" stroke-width="28"></circle>',
      ];

      let currentAngle = -Math.PI / 2;
      entries.forEach(([country, count], index) => {
        const fraction = count / total;
        const arc = fraction === 1 ? (Math.PI * 2 - 0.0001) : (Math.PI * 2 * fraction);
        const nextAngle = currentAngle + arc;
        svgParts.push(
          `<path d="${describeArc(120, 120, 78, currentAngle, nextAngle)}" fill="none" stroke="${countryColors[index % countryColors.length]}" stroke-width="28" stroke-linecap="butt"></path>`
        );
        currentAngle = nextAngle;

        const share = ((count / total) * 100).toFixed(1);
        const row = document.createElement('div');
        row.className = 'country-row';
        row.innerHTML = `
          <span class="country-swatch" style="background:${countryColors[index % countryColors.length]}"></span>
          <span class="country-name">${country}</span>
          <span class="country-count">${count}</span>
          <span class="country-share">${share}%</span>
        `;
        countryLegend.appendChild(row);
      });

      svgParts.push(`
        <text x="120" y="114" class="country-center-label">${total}</text>
        <text x="120" y="136" class="country-center-subtitle">Tickers</text>
      `);
      svgParts.push('</svg>');
      countryChartWrap.innerHTML = svgParts.join('');
    }

    function applyTickerSearch() {
      const query = tickerSearch.value.trim().toLowerCase();
      tickerList.querySelectorAll('.ticker-item').forEach((item) => {
        const visible = !query || item.dataset.search.includes(query);
        item.style.display = visible ? '' : 'none';
      });
    }

    function formatDate(timestamp) {
      return new Date(timestamp * 1000).toISOString().slice(0, 10);
    }

    function setLegend(point) {
      if (!point) {
        legendDate.textContent = '-';
        legendValue.textContent = '-';
        legendMeta.textContent = '-';
        return;
      }

      legendDate.textContent = formatDate(point.time);
      legendValue.textContent = point.value.toLocaleString(undefined, {
        minimumFractionDigits: 2,
        maximumFractionDigits: 4,
      });
      legendMeta.textContent = `${point.count} instruments represented`;
    }

    function updateSummary(data) {
      const first = data[0];
      const last = data[data.length - 1];
      const intervalLabel = intervalOptions.find((option) => option.key === activeInterval).label;
      const modeLabel = modeOptions.find((option) => option.key === activeMode).label;
      seriesName.textContent = `${modeLabel} ${intervalLabel}`;
      lastValue.textContent = last.value.toLocaleString(undefined, {
        minimumFractionDigits: 2,
        maximumFractionDigits: 4,
      });
      coverageValue.textContent = `${formatDate(first.time)} to ${formatDate(last.time)}`;
      updateFooter(data);
      setLegend(last);
    }

    function updateFooter(data) {
      const threshold = Math.max(1, Math.ceil(selectedSymbols.size * metadata.minValidRatio));
      const modeLabel = modeOptions.find((option) => option.key === activeMode).label;
      footerLeft.textContent = `${data.length.toLocaleString()} points loaded | ${modeLabel} | ${selectedSymbols.size} selected | min ${threshold} | ${activeRange} view`;
    }

    function shiftDate(baseDate, unit, amount) {
      const next = new Date(baseDate.getTime());
      if (unit === 'days') {
        next.setUTCDate(next.getUTCDate() + amount);
      }
      if (unit === 'months') {
        next.setUTCMonth(next.getUTCMonth() + amount);
      }
      if (unit === 'years') {
        next.setUTCFullYear(next.getUTCFullYear() + amount);
      }
      return next;
    }

    function isoWeekKey(date) {
      const current = new Date(Date.UTC(date.getUTCFullYear(), date.getUTCMonth(), date.getUTCDate()));
      const day = current.getUTCDay() || 7;
      current.setUTCDate(current.getUTCDate() + 4 - day);
      const yearStart = new Date(Date.UTC(current.getUTCFullYear(), 0, 1));
      const weekNo = Math.ceil((((current - yearStart) / 86400000) + 1) / 7);
      return `${current.getUTCFullYear()}-${String(weekNo).padStart(2, '0')}`;
    }

    function aggregateRows(rows, interval) {
      if (interval === 'daily') {
        return rows;
      }

      const buckets = new Map();
      rows.forEach((row) => {
        const date = new Date(row.time * 1000);
        let key;
        if (interval === 'weekly') {
          key = isoWeekKey(date);
        } else if (interval === 'monthly') {
          key = `${date.getUTCFullYear()}-${String(date.getUTCMonth() + 1).padStart(2, '0')}`;
        } else {
          key = `${date.getUTCFullYear()}`;
        }

        if (!buckets.has(key)) {
          buckets.set(key, []);
        }
        buckets.get(key).push(row);
      });

      return Array.from(buckets.keys()).sort().map((key) => {
        const bucket = buckets.get(key);
        const last = bucket[bucket.length - 1];
        const sum = bucket.reduce((acc, row) => acc + row.value, 0);
        const count = bucket.reduce((acc, row) => acc + row.count, 0);
        return {
          time: last.time,
          value: Number((sum / bucket.length).toFixed(6)),
          count: Math.round(count / bucket.length),
        };
      });
    }

    function aggregateVolumeRows(rows, interval) {
      if (interval === 'daily') {
        return rows;
      }

      const buckets = new Map();
      rows.forEach((row) => {
        const date = new Date(row.time * 1000);
        let key;
        if (interval === 'weekly') {
          key = isoWeekKey(date);
        } else if (interval === 'monthly') {
          key = `${date.getUTCFullYear()}-${String(date.getUTCMonth() + 1).padStart(2, '0')}`;
        } else {
          key = `${date.getUTCFullYear()}`;
        }

        if (!buckets.has(key)) {
          buckets.set(key, []);
        }
        buckets.get(key).push(row);
      });

      return Array.from(buckets.keys()).sort().map((key) => {
        const bucket = buckets.get(key);
        const last = bucket[bucket.length - 1];
        return {
          time: last.time,
          value: bucket.reduce((acc, row) => acc + row.value, 0),
        };
      });
    }

    function computeRawDailyRows() {
      if (!selectedSymbols.size) {
        return [];
      }

      const grouped = new Map();
      selectedSymbols.forEach((symbol) => {
        instruments[symbol].points.forEach((point) => {
          const time = point[0];
          const value = point[1];
          if (!grouped.has(time)) {
            grouped.set(time, { sum: 0, count: 0 });
          }
          const bucket = grouped.get(time);
          bucket.sum += value;
          bucket.count += 1;
        });
      });

      const threshold = Math.max(1, Math.ceil(selectedSymbols.size * metadata.minValidRatio));
      return Array.from(grouped.keys())
        .sort((a, b) => a - b)
        .map((time) => ({ time, ...grouped.get(time) }))
        .filter((row) => row.count >= threshold)
        .map((row) => ({
          time: row.time,
          value: Number((row.sum / row.count).toFixed(6)),
          count: row.count,
        }));
    }

    function computeIndexedDailyRows(weightMode) {
      if (!selectedSymbols.size) {
        return [];
      }

      const eligibleSymbols = Array.from(selectedSymbols).filter((symbol) => instruments[symbol].points.length);
      if (!eligibleSymbols.length) {
        return [];
      }

      let weightBySymbol = new Map();
      if (weightMode === 'market_cap') {
        const weightedSymbols = eligibleSymbols.filter((symbol) => Number(instruments[symbol].market_cap || 0) > 0);
        const totalCap = weightedSymbols.reduce((sum, symbol) => sum + Number(instruments[symbol].market_cap || 0), 0);
        weightedSymbols.forEach((symbol) => {
          weightBySymbol.set(symbol, Number(instruments[symbol].market_cap || 0) / totalCap);
        });
      } else {
        const equalWeight = 1 / eligibleSymbols.length;
        eligibleSymbols.forEach((symbol) => {
          weightBySymbol.set(symbol, equalWeight);
        });
      }

      const grouped = new Map();
      eligibleSymbols.forEach((symbol) => {
        const points = instruments[symbol].points;
        const baseValue = points[0][1];
        const weight = weightBySymbol.get(symbol) || 0;
        if (!baseValue || !weight) {
          return;
        }

        points.forEach((point) => {
          const time = point[0];
          const normalized = (point[1] / baseValue) * 100;
          if (!grouped.has(time)) {
            grouped.set(time, { weightedSum: 0, weightSum: 0, count: 0 });
          }
          const bucket = grouped.get(time);
          bucket.weightedSum += normalized * weight;
          bucket.weightSum += weight;
          bucket.count += 1;
        });
      });

      const threshold = Math.max(1, Math.ceil(selectedSymbols.size * metadata.minValidRatio));
      return Array.from(grouped.keys())
        .sort((a, b) => a - b)
        .map((time) => ({ time, ...grouped.get(time) }))
        .filter((row) => row.count >= threshold && row.weightSum > 0)
        .map((row) => ({
          time: row.time,
          value: Number((row.weightedSum / row.weightSum).toFixed(6)),
          count: row.count,
        }));
    }

    function computeVolumeDailyRows(priceDailyRows) {
      if (!selectedSymbols.size) {
        return [];
      }

      const validTimes = new Set(priceDailyRows.map((row) => row.time));
      const grouped = new Map();
      selectedSymbols.forEach((symbol) => {
        instruments[symbol].volume_points.forEach((point) => {
          const time = point[0];
          const value = point[1];
          if (!grouped.has(time)) {
            grouped.set(time, 0);
          }
          grouped.set(time, grouped.get(time) + value);
        });
      });

      return Array.from(grouped.keys())
        .sort((a, b) => a - b)
        .map((time) => ({ time, value: grouped.get(time) }))
        .filter((row) => validTimes.has(row.time));
    }

    function buildDatasetsFromSelection() {
      let daily;
      if (activeMode === 'raw') {
        daily = computeRawDailyRows();
      } else if (activeMode === 'equal_weight') {
        daily = computeIndexedDailyRows('equal_weight');
      } else {
        daily = computeIndexedDailyRows('market_cap');
      }
      return {
        daily,
        weekly: aggregateRows(daily, 'weekly'),
        monthly: aggregateRows(daily, 'monthly'),
        yearly: aggregateRows(daily, 'yearly'),
      };
    }

    function buildVolumeDatasetsFromSelection() {
      const daily = computeVolumeDailyRows(currentDatasets.daily);
      return {
        daily,
        weekly: aggregateVolumeRows(daily, 'weekly'),
        monthly: aggregateVolumeRows(daily, 'monthly'),
        yearly: aggregateVolumeRows(daily, 'yearly'),
      };
    }

    function recomputeFromSelection() {
      updateTickerCount();
      currentDatasets = buildDatasetsFromSelection();
      currentVolumeDatasets = buildVolumeDatasetsFromSelection();
      renderCountryComposition();
      renderSeries();
    }

    function applyRange() {
      const data = currentDatasets[activeInterval];
      if (!data.length) {
        return;
      }

      if (activeRange === 'All') {
        chart.timeScale().fitContent();
        syncVolumeToPriceRange();
        updateFooter(data);
        return;
      }

      const first = data[0].time;
      const last = data[data.length - 1].time;
      const lastDate = new Date(last * 1000);
      let fromDate = new Date(lastDate.getTime());

      if (activeRange === '1W') {
        fromDate = shiftDate(lastDate, 'days', -7);
      } else if (activeRange === '1M') {
        fromDate = shiftDate(lastDate, 'months', -1);
      } else if (activeRange === '3M') {
        fromDate = shiftDate(lastDate, 'months', -3);
      } else if (activeRange === '6M') {
        fromDate = shiftDate(lastDate, 'months', -6);
      } else if (activeRange === 'YTD') {
        fromDate = new Date(Date.UTC(lastDate.getUTCFullYear(), 0, 1));
      } else if (activeRange === '1Y') {
        fromDate = shiftDate(lastDate, 'years', -1);
      } else if (activeRange === '5Y') {
        fromDate = shiftDate(lastDate, 'years', -5);
      }

      const from = Math.max(first, Math.floor(fromDate.getTime() / 1000));
      chart.timeScale().setVisibleRange({ from, to: last });
      syncVolumeToPriceRange();
      updateFooter(data);
    }

    function renderSeries() {
      const data = currentDatasets[activeInterval];
      const volumeData = currentVolumeDatasets[activeInterval];
      if (!data.length) {
        areaSeries.setData([]);
        regressionSeries.setData([]);
        volumeSeries.setData([]);
        const intervalLabel = intervalOptions.find((option) => option.key === activeInterval).label;
        const modeLabel = modeOptions.find((option) => option.key === activeMode).label;
        seriesName.textContent = `${modeLabel} ${intervalLabel}`;
        lastValue.textContent = '-';
        coverageValue.textContent = 'No data';
        projectionValue.textContent = '-';
        footerLeft.textContent = 'No data for current selection';
        setLegend(null);
        syncButtons();
        return;
      }

      areaSeries.setData(data.map((point) => ({ time: point.time, value: point.value })));
      volumeSeries.setData(volumeData.map((point) => ({ time: point.time, value: point.value })));
      const regression = computeRegression(data);
      if (regression && !(activeScale === 'log' && regression.series.some((point) => point.value <= 0))) {
        regressionSeries.setData(regression.series);
        if (regression.projectedValue != null) {
          projectionValue.textContent = regression.projectedValue.toLocaleString(undefined, {
            minimumFractionDigits: 2,
            maximumFractionDigits: 4,
          });
        } else {
          projectionValue.textContent = '-';
        }
      } else {
        regressionSeries.setData([]);
        projectionValue.textContent = '-';
      }
      updateSummary(data);
      applyRange();
      syncVolumeToPriceRange();
      syncButtons();
    }

    chart.subscribeCrosshairMove((param) => {
      const data = currentDatasets[activeInterval];
      if (!param.point || !param.time || !data.length) {
        setLegend(data[data.length - 1] || null);
        return;
      }

      const match = data.find((point) => point.time === param.time);
      setLegend(match || data[data.length - 1]);
    });

    document.getElementById('select-all').addEventListener('click', () => {
      activeListName = null;
      selectedSymbols.clear();
      sortedSymbols.forEach((symbol) => selectedSymbols.add(symbol));
      tickerList.querySelectorAll('input[type="checkbox"]').forEach((input) => {
        input.checked = true;
      });
      recomputeFromSelection();
    });

    document.getElementById('clear-all').addEventListener('click', () => {
      activeListName = null;
      selectedSymbols.clear();
      tickerList.querySelectorAll('input[type="checkbox"]').forEach((input) => {
        input.checked = false;
      });
      recomputeFromSelection();
    });

    tickerSearch.addEventListener('input', applyTickerSearch);
    saveListButton.addEventListener('click', () => {
      saveCurrentSelectionAsList().catch((error) => {
        window.alert(error.message || 'Failed to save list');
      });
    });
    deleteListButton.addEventListener('click', () => {
      deleteCurrentList().catch((error) => {
        window.alert(error.message || 'Failed to delete list');
      });
    });

    const resizeObserver = new ResizeObserver((entries) => {
      for (const entry of entries) {
        const { width, height } = entry.contentRect;
        const volumeHeight = Math.min(160, Math.max(120, Math.round(height * 0.23)));
        chart.applyOptions({ width, height: height - volumeHeight });
        volumeChart.applyOptions({ width, height: volumeHeight });
        syncVolumeToPriceRange();
      }
    });
    resizeObserver.observe(document.getElementById('chart-card'));

    buildSavedLists();
    buildTickerList();
    applyPriceScaleMode();
    document.getElementById('footer-right').textContent = metadata.footer;
    applySavedList(activeListName);
  </script>
</body>
</html>
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a standalone TradingView-style dashboard for the average instrument history."
    )
    parser.add_argument(
        "--db",
        default="market_data.db",
        help="SQLite database generated by fetch_daily_history.py",
    )
    parser.add_argument(
        "--column",
        default="close",
        choices=sorted(VALID_COLUMNS),
        help="Column to average across instruments. Default: close",
    )
    parser.add_argument(
        "--output",
        default="plots/financial_dashboard.html",
        help="Output HTML path. Default: plots/financial_dashboard.html",
    )
    parser.add_argument(
        "--min-valid-ratio",
        type=float,
        default=0.6,
        help="Minimum share of instruments required for a day to be included. Default: 0.6",
    )
    return parser.parse_args()


def parse_number(raw: str) -> float | None:
    if raw in (None, ""):
        return None
    value = float(raw)
    if math.isnan(value) or math.isinf(value):
        return None
    return value


def to_timestamp(current: date) -> int:
    return calendar.timegm(datetime(current.year, current.month, current.day).utctimetuple())


def timestamp_to_datestr(timestamp: int) -> str:
    epoch = datetime(1970, 1, 1)
    return (epoch + timedelta(seconds=timestamp)).strftime("%Y-%m-%d")


def format_return(value: float) -> str:
    sign = "+" if value >= 0 else ""
    return f"{sign}{value:.2f}%"


def load_instrument_series(
    conn: sqlite3.Connection, column: str
) -> dict[str, dict[str, str | int | list[list[float | int]]]]:
    series: dict[str, dict[str, str | int | list[list[float | int]]]] = {}

    query = f"""
        SELECT i.ticker, i.company, i.country, i.currency,
               COALESCE(m.market_cap, 0) AS market_cap,
               p.day, p.{column}, p.volume
        FROM daily_prices p
        JOIN instruments i ON i.id = p.instrument_id
        LEFT JOIN market_cap_snapshots m
          ON m.instrument_id = i.id
         AND m.as_of_date = (
             SELECT MAX(latest.as_of_date)
             FROM market_cap_snapshots latest
             WHERE latest.instrument_id = i.id
         )
        WHERE p.{column} IS NOT NULL
        ORDER BY i.ticker, p.day
    """
    for symbol, company, country, currency, market_cap, current_date, value, volume in conn.execute(query):
        numeric = parse_number(value)
        if numeric is None:
            continue
        if symbol not in series:
            series[symbol] = {
                "company": company,
                "country": country or "Unknown",
                "currency": currency or "",
                "market_cap": int(market_cap or 0),
                "points": [],
                "volume_points": [],
            }
        timestamp = to_timestamp(datetime.strptime(current_date, "%Y-%m-%d").date())
        series[symbol]["points"].append([timestamp, round(numeric, 6)])
        series[symbol]["volume_points"].append([timestamp, int(volume or 0)])

    return series


def load_saved_lists(conn: sqlite3.Connection) -> list[dict[str, str | list[str]]]:
    rows = conn.execute(
        """
        SELECT l.name, l.is_system, i.ticker
        FROM ticker_lists l
        JOIN ticker_list_members m ON m.list_id = l.id
        JOIN instruments i ON i.id = m.instrument_id
        ORDER BY l.name, i.ticker
        """
    ).fetchall()
    grouped: dict[str, dict[str, str | bool | list[str]]] = {}
    for list_name, is_system, ticker in rows:
        if list_name not in grouped:
            grouped[list_name] = {"name": list_name, "is_system": bool(is_system), "members": []}
        grouped[list_name]["members"].append(ticker)  # type: ignore[index]
    return [
        grouped[list_name]
        for list_name in sorted(grouped)
    ]


def compute_daily_rows_from_series(
    instrument_series: dict[str, dict[str, str | list[list[float | int]]]],
    selected_symbols: set[str],
    min_valid_ratio: float,
) -> tuple[list[dict[str, float | int | str]], int]:
    grouped: dict[int, dict[str, float | int]] = defaultdict(lambda: {"sum": 0.0, "count": 0})

    for symbol in selected_symbols:
        entry = instrument_series[symbol]
        for point in entry["points"]:  # type: ignore[index]
            timestamp = int(point[0])
            value = float(point[1])
            grouped[timestamp]["sum"] = float(grouped[timestamp]["sum"]) + value
            grouped[timestamp]["count"] = int(grouped[timestamp]["count"]) + 1

    min_valid_count = max(1, math.ceil(len(selected_symbols) * min_valid_ratio))
    rows = []
    for timestamp in sorted(grouped):
        bucket = grouped[timestamp]
        count = int(bucket["count"])
        if count < min_valid_count:
            continue
        rows.append(
            {
                "time": timestamp,
                "date": timestamp_to_datestr(timestamp),
                "value": round(float(bucket["sum"]) / count, 6),
                "count": count,
            }
        )
    return rows, min_valid_count


def compute_performers(
    conn: sqlite3.Connection, column: str, valid_dates: set[str]
) -> tuple[list[dict[str, str | float]], list[dict[str, str | float]]]:
    history_by_instrument: dict[str, list[dict[str, str | float]]] = defaultdict(list)

    query = f"""
        SELECT i.ticker, i.company, p.day, p.{column}
        FROM daily_prices p
        JOIN instruments i ON i.id = p.instrument_id
        WHERE p.{column} IS NOT NULL
        ORDER BY i.ticker, p.day
    """
    for symbol, company, current_date, value in conn.execute(query):
        if current_date not in valid_dates:
            continue
        numeric = parse_number(value)
        if numeric is None:
            continue
        history_by_instrument[symbol].append(
            {
                "symbol": symbol,
                "company": company,
                "date": current_date,
                "value": numeric,
            }
        )

    performers = []
    for symbol, entries in history_by_instrument.items():
        ordered = sorted(entries, key=lambda item: str(item["date"]))
        first = ordered[0]
        last = ordered[-1]
        start_value = float(first["value"])
        end_value = float(last["value"])
        if start_value == 0:
            continue
        performers.append(
            {
                "symbol": symbol,
                "company": str(first["company"]),
                "start_date": str(first["date"]),
                "end_date": str(last["date"]),
                "return_pct": ((end_value / start_value) - 1) * 100,
            }
        )

    ranked = sorted(performers, key=lambda item: float(item["return_pct"]))
    bucket_size = max(1, math.ceil(len(ranked) * 0.2))
    bottom = ranked[:bucket_size]
    top = list(reversed(ranked[-bucket_size:]))
    return top, bottom


def render_performer_rows(performers: list[dict[str, str | float]]) -> str:
    rows = []
    for item in performers:
        return_pct = float(item["return_pct"])
        return_class = "positive" if return_pct >= 0 else "negative"
        rows.append(
            """
        <article class="performer-row">
          <div>
            <div class="performer-symbol">{symbol}</div>
            <div class="performer-company">{company}</div>
            <div class="performer-meta">{start_date} to {end_date}</div>
          </div>
          <div class="performer-return {return_class}">{return_pct}</div>
        </article>""".format(
                symbol=item["symbol"],
                company=item["company"],
                start_date=item["start_date"],
                end_date=item["end_date"],
                return_class=return_class,
                return_pct=format_return(return_pct),
            )
        )
    return "\n".join(rows)


def period_key(current: date, interval: str) -> tuple[int, int]:
    if interval == "weekly":
        iso_year, iso_week, _ = current.isocalendar()
        return iso_year, iso_week
    if interval == "monthly":
        return current.year, current.month
    if interval == "yearly":
        return current.year, 1
    raise ValueError(f"Unsupported interval: {interval}")


def aggregate_series(rows: list[dict[str, float | int | str]], interval: str) -> list[dict[str, float | int]]:
    buckets: dict[tuple[int, int], list[dict[str, float | int | str]]] = defaultdict(list)
    for row in rows:
        current = datetime.strptime(str(row["date"]), "%Y-%m-%d").date()
        buckets[period_key(current, interval)].append(row)

    aggregated = []
    for key in sorted(buckets):
        bucket = buckets[key]
        last_row = bucket[-1]
        aggregated.append(
            {
                "time": int(last_row["time"]),
                "value": round(sum(float(item["value"]) for item in bucket) / len(bucket), 6),
                "count": round(sum(int(item["count"]) for item in bucket) / len(bucket)),
            }
        )
    return aggregated


def build_datasets(rows: list[dict[str, float | int | str]]) -> dict[str, list[dict[str, float | int]]]:
    daily = [
        {"time": int(row["time"]), "value": float(row["value"]), "count": int(row["count"])}
        for row in rows
    ]
    return {
        "daily": daily,
        "weekly": aggregate_series(rows, "weekly"),
        "monthly": aggregate_series(rows, "monthly"),
        "yearly": aggregate_series(rows, "yearly"),
    }


def build_html(
    datasets: dict[str, list[dict[str, float | int]]],
    column: str,
    instrument_count: int,
    min_valid_count: int,
    min_valid_ratio: float,
    instrument_series: dict[str, dict[str, str | list[list[float | int]]]],
    saved_lists: list[dict[str, str | list[str]]],
    top_performers: list[dict[str, str | float]],
    bottom_performers: list[dict[str, str | float]],
) -> str:
    daily = datasets["daily"]
    first = timestamp_to_datestr(int(daily[0]["time"]))
    last = timestamp_to_datestr(int(daily[-1]["time"]))
    title = f"Average {column.replace('_', ' ').title()} Market Dashboard"
    footer = (
        f"Coverage {first} to {last} | {len(daily):,} trading dates | "
        f"minimum {min_valid_count}/{instrument_count} instruments per day | "
        f"{daily[-1]['count']} instruments on latest point"
    )
    metadata = {"footer": footer, "minValidRatio": min_valid_ratio}

    html = HTML_TEMPLATE
    html = html.replace("__TITLE__", title)
    html = html.replace("__COLUMN_LABEL__", column.replace("_", " ").title())
    html = html.replace("__FOOTER_TEXT__", footer)
    html = html.replace("__TOP_PERFORMERS_HTML__", render_performer_rows(top_performers))
    html = html.replace("__BOTTOM_PERFORMERS_HTML__", render_performer_rows(bottom_performers))
    html = html.replace("__DATASETS_JSON__", json.dumps(datasets, separators=(",", ":")))
    html = html.replace("__INSTRUMENTS_JSON__", json.dumps(instrument_series, separators=(",", ":")))
    html = html.replace("__LISTS_JSON__", json.dumps(saved_lists, separators=(",", ":")))
    html = html.replace("__METADATA_JSON__", json.dumps(metadata, separators=(",", ":")))
    return html


def generate_dashboard_html(db_path: Path, column: str, min_valid_ratio: float) -> str:
    conn = sqlite3.connect(db_path)
    try:
        instrument_series = load_instrument_series(conn, column)
        instrument_count = len(instrument_series)
        rows, min_valid_count = compute_daily_rows_from_series(
            instrument_series, set(instrument_series), min_valid_ratio
        )
        if not rows:
            raise SystemExit("No rows found to plot.")

        datasets = build_datasets(rows)
        valid_dates = {str(row["date"]) for row in rows}
        saved_lists = load_saved_lists(conn)
        top_performers, bottom_performers = compute_performers(conn, column, valid_dates)
        return build_html(
            datasets,
            column,
            instrument_count,
            min_valid_count,
            min_valid_ratio,
            instrument_series,
            saved_lists,
            top_performers,
            bottom_performers,
        )
    finally:
        conn.close()


def main() -> int:
    args = parse_args()
    db_path = Path(args.db)
    output_path = Path(args.output)

    if not db_path.exists():
        raise SystemExit(f"Database file not found: {db_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        generate_dashboard_html(db_path, args.column, args.min_valid_ratio),
        encoding="utf-8",
    )

    print(f"Saved financial dashboard to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
