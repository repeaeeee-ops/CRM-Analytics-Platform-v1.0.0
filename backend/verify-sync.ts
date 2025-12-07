/**
 * Comprehensive Data Synchronization Verification Script
 * 
 * This script verifies that:
 * 1. Database connections work
 * 2. AmoCRM API is accessible
 * 3. Event data is syncing correctly
 * 4. All custom field IDs are correct
 */

import { PrismaClient } from '@prisma/client';
import axios from 'axios';
import * as fs from 'fs';

const prisma = new PrismaClient();

// AmoCRM Configuration
const BASE_URL = 'https://ibgpropertyhkt.amocrm.ru/api/v4';
const TOKENS_PATH = './tokens.json';

interface VerificationResult {
    step: string;
    status: 'PASS' | 'FAIL' | 'WARNING';
    message: string;
    details?: any;
}

const results: VerificationResult[] = [];

async function loadTokens() {
    try {
        const data = fs.readFileSync(TOKENS_PATH, 'utf-8');
        return JSON.parse(data);
    } catch (error) {
        throw new Error(`Failed to load tokens: ${error.message}`);
    }
}

async function verifyDatabase() {
    console.log('\n🔍 Step 1: Verifying Database Connection...');
    try {
        await prisma.$connect();
        const count = await prisma.amoEvent.count();
        results.push({
            step: 'Database Connection',
            status: 'PASS',
            message: `Connected successfully. Found ${count} events in database.`,
            details: { eventCount: count }
        });
        console.log('✅ Database connection: OK');
    } catch (error) {
        results.push({
            step: 'Database Connection',
            status: 'FAIL',
            message: `Database connection failed: ${error.message}`
        });
        console.log('❌ Database connection: FAILED');
    }
}

async function verifyAmoCRMConnection() {
    console.log('\n🔍 Step 2: Verifying AmoCRM API Connection...');
    try {
        const tokens = await loadTokens();
        const response = await axios.get(`${BASE_URL}/account`, {
            headers: {
                'Authorization': `Bearer ${tokens.access_token}`
            }
        });

        results.push({
            step: 'AmoCRM Connection',
            status: 'PASS',
            message: 'AmoCRM API is accessible',
            details: {
                accountId: response.data.id,
                accountName: response.data.name,
                subdomain: response.data.subdomain
            }
        });
        console.log('✅ AmoCRM connection: OK');
    } catch (error) {
        results.push({
            step: 'AmoCRM Connection',
            status: 'FAIL',
            message: `AmoCRM API connection failed: ${error.message}`
        });
        console.log('❌ AmoCRM connection: FAILED');
    }
}

async function verifyCustomFields() {
    console.log('\n🔍 Step 3: Verifying Custom Field IDs...');
    try {
        const tokens = await loadTokens();
        const response = await axios.get(`${BASE_URL}/leads/custom_fields`, {
            headers: {
                'Authorization': `Bearer ${tokens.access_token}`
            }
        });

        const customFields = response.data._embedded.custom_fields;
        
        // Expected field IDs (from amo-events.service.ts)
        const expectedFields = {
            'request_location': 730965,
            'leadCustomerCategory': 725587,
            'leadLeadSource': 722813,
            'language': 722601,
            'meeting_type': 730881,
            'deal_type': 730883,
            'decline_reason': 731123,
            'deposit_date': 733087,
            'partner_id': 715701,
            'commission': 733325,
            'market': 722819,
            'property_type': 726475,
        };

        const fieldVerification: any = {};
        for (const [key, expectedId] of Object.entries(expectedFields)) {
            const field = customFields.find((f: any) => f.id === expectedId);
            fieldVerification[key] = {
                expectedId,
                found: !!field,
                actualName: field?.name || 'NOT FOUND'
            };
        }

        const allFieldsValid = Object.values(fieldVerification).every((f: any) => f.found);
        
        results.push({
            step: 'Custom Field Verification',
            status: allFieldsValid ? 'PASS' : 'WARNING',
            message: allFieldsValid 
                ? 'All custom field IDs are correct' 
                : 'Some custom field IDs may be incorrect',
            details: fieldVerification
        });

        if (allFieldsValid) {
            console.log('✅ Custom fields: ALL VERIFIED');
        } else {
            console.log('⚠️  Custom fields: SOME ISSUES DETECTED');
        }
    } catch (error) {
        results.push({
            step: 'Custom Field Verification',
            status: 'FAIL',
            message: `Failed to verify custom fields: ${error.message}`
        });
        console.log('❌ Custom field verification: FAILED');
    }
}

async function verifyEventSynchronization() {
    console.log('\n🔍 Step 4: Verifying Event Synchronization...');
    try {
        // Check if we have recent events
        const recentEvents = await prisma.amoEvent.findMany({
            where: {
                dateCreated: {
                    gte: new Date(Date.now() - 7 * 24 * 60 * 60 * 1000) // Last 7 days
                }
            },
            orderBy: { dateCreated: 'desc' },
            take: 5
        });

        const totalEvents = await prisma.amoEvent.count();
        const uniqueLeads = await prisma.amoEvent.groupBy({
            by: ['leadId'],
            where: { leadId: { not: null } }
        });

        const stats = {
            totalEvents,
            uniqueLeads: uniqueLeads.length,
            recentEvents: recentEvents.length,
            lastEventDate: recentEvents[0]?.dateCreated,
            eventTypes: await prisma.amoEvent.groupBy({
                by: ['eventType'],
                _count: { id: true }
            })
        };

        const hasRecentData = recentEvents.length > 0;

        results.push({
            step: 'Event Synchronization',
            status: hasRecentData ? 'PASS' : 'WARNING',
            message: hasRecentData 
                ? `Synchronization working. ${recentEvents.length} events in last 7 days.`
                : 'No recent events found. Consider running manual sync.',
            details: stats
        });

        if (hasRecentData) {
            console.log(`✅ Event sync: ${recentEvents.length} recent events found`);
        } else {
            console.log('⚠️  Event sync: No recent events (consider manual sync)');
        }
    } catch (error) {
        results.push({
            step: 'Event Synchronization',
            status: 'FAIL',
            message: `Failed to verify event sync: ${error.message}`
        });
        console.log('❌ Event sync verification: FAILED');
    }
}

async function verifyDataIntegrity() {
    console.log('\n🔍 Step 5: Verifying Data Integrity...');
    try {
        // Check for null/missing critical fields
        const eventsWithoutLeadId = await prisma.amoEvent.count({
            where: { leadId: null }
        });

        const eventsWithoutType = await prisma.amoEvent.count({
            where: { eventType: null }
        });

        const totalEvents = await prisma.amoEvent.count();
        const integrityScore = ((totalEvents - eventsWithoutLeadId - eventsWithoutType) / totalEvents) * 100;

        results.push({
            step: 'Data Integrity',
            status: integrityScore > 95 ? 'PASS' : 'WARNING',
            message: `Data integrity score: ${integrityScore.toFixed(2)}%`,
            details: {
                totalEvents,
                eventsWithoutLeadId,
                eventsWithoutType,
                integrityScore: integrityScore.toFixed(2)
            }
        });

        if (integrityScore > 95) {
            console.log(`✅ Data integrity: ${integrityScore.toFixed(2)}% (excellent)`);
        } else {
            console.log(`⚠️  Data integrity: ${integrityScore.toFixed(2)}% (needs improvement)`);
        }
    } catch (error) {
        results.push({
            step: 'Data Integrity',
            status: 'FAIL',
            message: `Failed to verify data integrity: ${error.message}`
        });
        console.log('❌ Data integrity check: FAILED');
    }
}

async function verifyAPIEndpoints() {
    console.log('\n🔍 Step 6: Verifying Backend API Endpoints...');
    try {
        const baseUrl = 'http://localhost:3000';
        const endpoints = [
            '/amo-events/health',
            '/amo-events/stats',
            '/analytics/summary',
        ];

        const endpointResults: any[] = [];
        
        for (const endpoint of endpoints) {
            try {
                const response = await axios.get(`${baseUrl}${endpoint}`, {
                    params: endpoint === '/analytics/summary' ? {
                        startDate: new Date(Date.now() - 30 * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
                        endDate: new Date().toISOString().split('T')[0]
                    } : {}
                });
                endpointResults.push({
                    endpoint,
                    status: response.status === 200 ? 'OK' : 'ERROR',
                    statusCode: response.status
                });
            } catch (error) {
                endpointResults.push({
                    endpoint,
                    status: 'ERROR',
                    error: error.message
                });
            }
        }

        const allEndpointsOk = endpointResults.every(e => e.status === 'OK');

        results.push({
            step: 'API Endpoints',
            status: allEndpointsOk ? 'PASS' : 'WARNING',
            message: allEndpointsOk 
                ? 'All critical endpoints are accessible' 
                : 'Some endpoints may not be accessible (ensure backend is running)',
            details: endpointResults
        });

        if (allEndpointsOk) {
            console.log('✅ API endpoints: ALL ACCESSIBLE');
        } else {
            console.log('⚠️  API endpoints: SOME MAY BE DOWN');
        }
    } catch (error) {
        results.push({
            step: 'API Endpoints',
            status: 'WARNING',
            message: 'Could not verify endpoints (backend may not be running)',
            details: { error: error.message }
        });
        console.log('⚠️  API endpoint check: SKIPPED (backend not running)');
    }
}

async function generateReport() {
    console.log('\n📊 Generating Verification Report...\n');
    console.log('='.repeat(80));
    console.log('COMPREHENSIVE DATA SYNCHRONIZATION VERIFICATION REPORT');
    console.log('='.repeat(80));
    console.log(`Generated: ${new Date().toISOString()}\n`);

    const passed = results.filter(r => r.status === 'PASS').length;
    const warnings = results.filter(r => r.status === 'WARNING').length;
    const failed = results.filter(r => r.status === 'FAIL').length;

    console.log(`✅ PASSED: ${passed}`);
    console.log(`⚠️  WARNINGS: ${warnings}`);
    console.log(`❌ FAILED: ${failed}\n`);

    console.log('-'.repeat(80));
    for (const result of results) {
        const icon = result.status === 'PASS' ? '✅' : result.status === 'WARNING' ? '⚠️' : '❌';
        console.log(`${icon} ${result.step}: ${result.message}`);
        if (result.details) {
            console.log(`   Details: ${JSON.stringify(result.details, null, 2)}`);
        }
        console.log('-'.repeat(80));
    }

    // Save to file
    const reportPath = './verification-report.json';
    fs.writeFileSync(reportPath, JSON.stringify({
        timestamp: new Date().toISOString(),
        summary: { passed, warnings, failed },
        results
    }, null, 2));
    
    console.log(`\n📄 Full report saved to: ${reportPath}\n`);

    // Overall status
    const overallStatus = failed === 0 ? (warnings === 0 ? 'EXCELLENT' : 'GOOD') : 'ISSUES DETECTED';
    console.log(`\n🎯 OVERALL STATUS: ${overallStatus}\n`);

    if (failed > 0) {
        console.log('❗ ACTION REQUIRED: Please fix the failed items above.\n');
    } else if (warnings > 0) {
        console.log('💡 RECOMMENDATIONS: Review warnings for potential improvements.\n');
    } else {
        console.log('🎉 ALL SYSTEMS OPERATIONAL!\n');
    }
}

async function main() {
    console.log('🚀 Starting Comprehensive Verification...\n');
    
    try {
        await verifyDatabase();
        await verifyAmoCRMConnection();
        await verifyCustomFields();
        await verifyEventSynchronization();
        await verifyDataIntegrity();
        await verifyAPIEndpoints();
        await generateReport();
    } catch (error) {
        console.error('Fatal error during verification:', error);
    } finally {
        await prisma.$disconnect();
    }
}

main();

