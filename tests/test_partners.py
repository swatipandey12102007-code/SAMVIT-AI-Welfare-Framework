import unittest
import os
import json
from services.partnerDataService import (
    get_parsed_partners,
    resolve_location_by_pin,
    resolve_location_by_coords
)
from app import app

class TestPartnersTabAndIngestion(unittest.TestCase):

    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True

    def test_01_pdf_and_postal_data_ingestion(self):
        """Tests that partner PDFs and Postal HOs are ingested into structured JSON collections."""
        parsed = get_parsed_partners()
        self.assertIn('scas', parsed)
        self.assertIn('psbs', parsed)
        self.assertIn('mfi_coop', parsed)
        self.assertIn('postal_partners', parsed)

        # 38 SCAs
        self.assertEqual(len(parsed['scas']), 38)
        # 11+ PSBs
        self.assertGreaterEqual(len(parsed['psbs']), 11)
        # 9 MFI/Cooperative Banks
        self.assertGreaterEqual(len(parsed['mfi_coop']), 9)
        # 811 Head Post Offices (HO / IPPB Desks)
        self.assertEqual(len(parsed['postal_partners']), 811)

    def test_02_location_resolution_pipeline(self):
        """Tests PIN code and GPS coordinate resolution using postal CSV index."""
        loc_delhi = resolve_location_by_pin('110001')
        self.assertIsNotNone(loc_delhi)
        self.assertEqual(loc_delhi['pincode'], '110001')
        self.assertEqual(loc_delhi['state'].lower(), 'delhi')

        loc_vns = resolve_location_by_pin('221001')
        self.assertIsNotNone(loc_vns)
        self.assertIn('Varanasi', loc_vns['district'])

        loc_gps = resolve_location_by_coords(28.6139, 77.2090)
        self.assertIsNotNone(loc_gps)
        self.assertEqual(loc_gps['state'].lower(), 'delhi')

    def test_03_partners_page_route(self):
        """Tests GET /partners/ renders 200 OK and contains India map and search input."""
        res = self.app.get('/partners/')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Nearest Channel Partners', res.data)
        self.assertIn(b'partnersMap', res.data)
        self.assertIn(b'schemeSearchInput', res.data)

    def test_04_api_resolve_location(self):
        """Tests GET /partners/api/resolve-location endpoint."""
        res = self.app.get('/partners/api/resolve-location?pincode=110001')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(data['pincode'], '110001')

    def test_05_api_match_partners(self):
        """Tests GET /partners/api/match endpoint returns nearest partners with distance_km, all partners, & documents checklist."""
        res = self.app.get('/partners/api/match?pincode=221001&district=Varanasi&state=Uttar%20Pradesh')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertIn('cards', data)
        self.assertIn('nearest_partners', data)
        self.assertGreater(len(data['nearest_partners']), 0)
        self.assertIn('distance_km', data['nearest_partners'][0])
        self.assertIn('all_partners', data)
        self.assertGreaterEqual(len(data['all_partners']), 150)
        self.assertIn('documents_checklist', data)
        self.assertGreater(len(data['documents_checklist']), 0)

    def test_06_scheme_selection_and_channel_mapping(self):
        """Tests Scheme Filter Bar rendering, nearest partner calculation, and allowed_channels API mapping."""
        res_page = self.app.get('/partners/?scheme_id=1')
        self.assertEqual(res_page.status_code, 200)
        self.assertIn(b'schemeSearchInput', res_page.data)
        self.assertIn(b'schemeSearchBtn', res_page.data)
        self.assertIn(b'Enter PIN', res_page.data)
        self.assertIn(b'schemeSearchBufferAlert', res_page.data)
        self.assertIn(b'SCHEME_CHANNEL_MAPPING', res_page.data)

        res_api = self.app.get('/partners/api/match?pincode=400001&scheme_id=1')
        self.assertEqual(res_api.status_code, 200)
        data = res_api.get_json()
        self.assertTrue(data['success'])
        self.assertIn('allowed_channels', data['scheme'])
        self.assertIn('match_score', data['scheme'])
        self.assertIsInstance(data['scheme']['allowed_channels'], list)
        self.assertIn('nearest_partners', data)

if __name__ == '__main__':
    unittest.main()
