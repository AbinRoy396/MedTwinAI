"""Synthetic unit tests for the offline attribution study."""
import unittest
import torch

from scripts.v5_attribution import integrated, ablate, cam, network


class AttributionTests(unittest.TestCase):
    def test_binary_midpoints_do_not_mix_inputs(self):
        model = torch.nn.Linear(3,1).eval()
        x = torch.tensor([[4.,3.,2.],[-4.,0.,2.]])
        actual = integrated(model,x,11)
        torch.testing.assert_close(actual, x*model.weight)
        torch.testing.assert_close(actual.sum(1), (model(x)-model(torch.zeros_like(x))).flatten())

    def test_invalid_explanations(self):
        for m,x in [(torch.nn.Linear(3,1),torch.ones(1,3)),
                    (torch.nn.Linear(3,1).eval(),torch.full((1,3),float("nan"))),
                    (torch.nn.Linear(3,2).eval(),torch.ones(1,3))]:
            with self.assertRaises(ValueError):
                integrated(m,x)

    def test_aligned_ablations(self):
        x = torch.ones(2,12,1000)
        attr = torch.zeros_like(x)
        attr[0,11,999] = -1
        attr[1,1,185] = 1
        lead = ablate(x,attr,"lead",True)
        segment = ablate(x,attr,"time",True)
        self.assertEqual(float(lead[0,11].sum()+lead[1,1].sum()),0)
        self.assertEqual(float(segment[0,:,900:].sum()+segment[1,:,100:200].sum()),0)
        self.assertEqual(float(x.sum()-lead.sum()),2000)
        self.assertEqual(float(x.sum()-segment.sum()),2400)

    def test_image_tiles_and_cam(self):
        x = torch.ones(1,1,28,28)
        attr = torch.zeros_like(x)
        attr[:,:,10,25] = -5
        z = ablate(x,attr,"tile",True)
        self.assertEqual(float(z[:,:,7:14,21:].sum()),0)
        self.assertEqual(float(x.sum()-z.sum()),49)
        heat = cam(network("cxr").eval(),x)
        self.assertEqual(tuple(heat.shape),(1,14,14))
        self.assertTrue(torch.isfinite(heat).all() and (heat>=0).all())
