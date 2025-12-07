# 🚀 Quick Start Guide - CRM Analytics Platform

## ⚡ 5-Minute Setup

### Prerequisites
- Node.js 18+ installed
- PostgreSQL database running
- AmoCRM account with API access

---

## 📦 Installation

```bash
# 1. Backend Setup
cd backend
npm install
npx prisma generate

# 2. Frontend Setup
cd ../frontend
npm install
```

---

## ⚙️ Configuration

### Backend Environment
```bash
cd backend
# Copy example file
cp .env.example .env

# Edit .env with your values:
# - DATABASE_URL (PostgreSQL connection string)
# - AmoCRM credentials (already configured)
```

### Frontend Environment
```bash
cd frontend
# Copy example file
cp .env.example .env.local

# Edit .env.local:
# - NEXT_PUBLIC_API_URL=http://localhost:3000
# - AmoCRM settings (already configured)
```

---

## 🗄️ Database Setup

```bash
cd backend
npx prisma migrate deploy
```

---

## 🏃 Run the Platform

### Terminal 1 - Backend
```bash
cd backend
npm run start:dev
```
Wait for: `🚀 Application is running on: http://localhost:3000`

### Terminal 2 - Frontend
```bash
cd frontend
npm run dev
```
Wait for: `Ready on http://localhost:3001`

---

## 📊 Initial Data Sync

### Option 1: Quick Sync (24 hours)
```bash
cd backend
npm run sync:quick
```

### Option 2: Full Sync (30 days)
```bash
npm run sync:manual
```

---

## ✅ Verify Everything Works

```bash
cd backend
npm run verify
```

Expected output:
```
✅ Database connection: OK
✅ AmoCRM connection: OK
✅ Custom fields: ALL VERIFIED
✅ Event sync: [X] events found
✅ Data integrity: XX.X%
✅ API endpoints: ALL ACCESSIBLE
🎯 OVERALL STATUS: EXCELLENT
```

---

## 🌐 Access the Platform

Open in your browser:

- **Main Dashboard**: http://localhost:3001
- **Event Analytics**: http://localhost:3001/events-analytics
- **Backend API**: http://localhost:3000

---

## 🎯 What to Do First

1. **Check Main Dashboard**
   - View KPIs (Revenue, Deals, Conversion, etc.)
   - Explore charts and tables
   - Change date range to filter data

2. **Explore Event Analytics**
   - Click purple "Event Analytics" button
   - View event distribution
   - Check conversion funnel
   - Analyze markets and property types
   - Click "Sync Now" to refresh data

3. **Test API Endpoints**
   ```bash
   # Health check
   curl http://localhost:3000/amo-events/health
   
   # Get stats
   curl http://localhost:3000/amo-events/stats
   
   # Get summary
   curl "http://localhost:3000/analytics/summary?startDate=2025-01-01&endDate=2025-12-31"
   ```

---

## 🔧 Common Commands

```bash
# Backend
npm run start:dev      # Start development server
npm run build          # Build for production
npm run start:prod     # Run production build
npm run verify         # Run verification script
npm run sync:quick     # Quick sync (24h)
npm run sync:manual    # Manual sync (30 days)

# Frontend
npm run dev            # Start development server
npm run build          # Build for production
npm run start          # Run production build
npm run lint           # Check for errors
```

---

## 🚨 Troubleshooting

### No data showing?
```bash
# Check sync status
curl http://localhost:3000/amo-events/stats

# Run manual sync
cd backend
npm run sync:manual
```

### Backend won't start?
```bash
# Check database connection
cd backend
npx prisma studio  # Opens DB GUI

# Check environment variables
cat .env
```

### Frontend errors?
```bash
# Check API URL
cat frontend/.env.local

# Verify backend is running
curl http://localhost:3000/amo-events/health
```

---

## 📚 Next Steps

1. Read full documentation: `PLATFORM_REPORT.md`
2. Set up automated backups
3. Configure production environment
4. Customize dashboards
5. Add team members

---

## 🎉 You're Ready!

Your platform is now running and ready for use. Enjoy! 🚀

**Need help?** Check `PLATFORM_REPORT.md` for detailed information.

