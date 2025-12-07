import axios from 'axios';
import * as dotenv from 'dotenv';
import * as path from 'path';

// Load environment variables
dotenv.config({ path: path.resolve(__dirname, '../../../.env') });

interface CustomField {
    id: number;
    name: string;
    code?: string;
    type: string;
    entity_type: string;
}

interface CustomFieldMapping {
    [key: string]: number;
}

async function fetchCustomFields() {
    const baseUrl = process.env.AMO_BASE_URL;
    const accessToken = process.env.AMO_ACCESS_TOKEN;

    if (!baseUrl || !accessToken) {
        console.error('❌ AMO_BASE_URL or AMO_ACCESS_TOKEN is not configured in .env file');
        process.exit(1);
    }

    console.log('🔍 Fetching custom fields from AmoCRM...\n');

    try {
        // Fetch leads custom fields
        const leadsResponse = await axios.get(`${baseUrl}/api/v4/leads/custom_fields`, {
            headers: {
                'Authorization': `Bearer ${accessToken}`,
            },
        });

        const customFields: CustomField[] = leadsResponse.data?._embedded?.custom_fields || [];

        console.log(`✅ Found ${customFields.length} custom fields for leads\n`);
        console.log('📋 Custom Fields List:\n');
        console.log('='.repeat(80));

        // Field name mappings we're looking for
        const fieldMappings: { [key: string]: string[] } = {
            request_location: ['request location', 'локация запроса', 'location', 'местоположение'],
            customer_category: ['customer category', 'категория клиента', 'category', 'категория'],
            lead_source: ['lead source', 'источник лида', 'source', 'источник'],
            lead_source_de: ['lead source detail', 'детальный источник', 'source detail'],
            language: ['language', 'язык', 'lang'],
            meeting_type: ['meeting type', 'тип встречи', 'meeting', 'встреча'],
            deal_type: ['deal type', 'тип сделки', 'type', 'тип'],
            decline_reason: ['decline reason', 'причина отказа', 'decline', 'отказ'],
            deposit_date: ['deposit date', 'дата депозита', 'deposit', 'депозит'],
            partner_id: ['partner id', 'партнер', 'partner'],
            commission: ['commission', 'комиссия'],
            market: ['market', 'рынок'],
            property_type: ['property type', 'тип недвижимости', 'property'],
            quality_color: ['quality color', 'цвет качества', 'quality', 'качество'],
        };

        const foundMappings: CustomFieldMapping = {};
        const notFoundFields: string[] = [];

        // Display all fields
        customFields.forEach((field) => {
            const fieldName = field.name.toLowerCase();
            const fieldCode = field.code?.toLowerCase() || '';

            console.log(`ID: ${field.id.toString().padEnd(10)} | Name: ${field.name.padEnd(35)} | Code: ${field.code || 'N/A'}`);

            // Try to match with our field mappings
            for (const [key, searchTerms] of Object.entries(fieldMappings)) {
                if (foundMappings[key]) continue; // Already found

                const isMatch = searchTerms.some(term =>
                    fieldName.includes(term.toLowerCase()) ||
                    fieldCode.includes(term.toLowerCase())
                );

                if (isMatch) {
                    foundMappings[key] = field.id;
                }
            }
        });

        console.log('='.repeat(80));
        console.log('\n📊 Matched Field IDs:\n');
        console.log('='.repeat(80));

        // Check which fields were found
        for (const key of Object.keys(fieldMappings)) {
            if (foundMappings[key]) {
                console.log(`✅ ${key.padEnd(25)}: ${foundMappings[key]}`);
            } else {
                console.log(`❌ ${key.padEnd(25)}: NOT FOUND`);
                notFoundFields.push(key);
            }
        }

        console.log('='.repeat(80));

        // Generate configuration code
        console.log('\n📝 Configuration Code:\n');
        console.log('```typescript');
        console.log('export const CUSTOM_FIELD_IDS = {');
        for (const [key, id] of Object.entries(foundMappings)) {
            console.log(`    ${key}: ${id},`);
        }
        for (const key of notFoundFields) {
            console.log(`    ${key}: null, // NOT FOUND - Please set manually`);
        }
        console.log('};');
        console.log('```\n');

        // Generate .env format
        console.log('📝 Environment Variables Format:\n');
        console.log('```env');
        for (const [key, id] of Object.entries(foundMappings)) {
            console.log(`AMO_FIELD_${key.toUpperCase()}=${id}`);
        }
        for (const key of notFoundFields) {
            console.log(`AMO_FIELD_${key.toUpperCase()}=# NOT FOUND - Please set manually`);
        }
        console.log('```\n');

        if (notFoundFields.length > 0) {
            console.log('⚠️  Warning: Some fields were not automatically matched.');
            console.log('   Please review the full list above and manually map these fields:');
            notFoundFields.forEach(field => console.log(`   - ${field}`));
        } else {
            console.log('✅ All fields were successfully matched!');
        }

    } catch (error: any) {
        console.error('❌ Error fetching custom fields:', error.message);
        if (axios.isAxiosError(error)) {
            console.error('Response status:', error.response?.status);
            console.error('Response data:', JSON.stringify(error.response?.data, null, 2));
        }
        process.exit(1);
    }
}

// Run the script
fetchCustomFields().catch(console.error);
