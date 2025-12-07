const axios = require('axios');

async function verify() {
    try {
        const startDate = '2024-01-01';
        const endDate = '2024-11-29';

        console.log(`Testing with dates: ${startDate} to ${endDate}`);

        console.log('\nCalling http://localhost:3000/analytics/summary...');
        const summary = await axios.get('http://localhost:3000/analytics/summary', {
            params: { startDate, endDate }
        });
        console.log('Summary Response Status:', summary.status);
        console.log('Summary Data Keys:', Object.keys(summary.data));
        console.log('Total Revenue:', summary.data.totalRevenue);
        console.log('Total Deals:', summary.data.totalDeals);

        console.log('\nCalling http://localhost:3000/analytics/revenue/monthly...');
        const revenue = await axios.get('http://localhost:3000/analytics/revenue/monthly', {
            params: { startDate, endDate }
        });
        console.log('Revenue Response Status:', revenue.status);
        console.log('Revenue Data Length:', revenue.data.length);
        if (revenue.data.length > 0) {
            console.log('Sample Revenue Item:', revenue.data[0]);
        }

        console.log('\nVerification Successful!');
    } catch (error) {
        console.error('Verification Failed:', error.message);
        if (error.response) {
            console.error('Response Data:', error.response.data);
        }
        console.log('Make sure the backend is running on port 3000.');
    }
}

verify();
