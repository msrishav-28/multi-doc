/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: '#172033',
        line: '#d9e0ea',
        panel: '#ffffff',
        canvas: '#f5f7fb',
        muted: '#667085',
        brand: '#2563eb',
        success: '#059669',
      },
      boxShadow: {
        soft: '0 12px 30px rgba(21, 35, 66, 0.08)',
      },
    },
  },
  plugins: [],
};
