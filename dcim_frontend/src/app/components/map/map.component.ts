import { Component, OnInit, OnDestroy, AfterViewInit, Inject, PLATFORM_ID, Input } from '@angular/core';
import { CommonModule, isPlatformBrowser } from '@angular/common';
import { Router } from '@angular/router';
import { Subscription } from 'rxjs';
import { TitleService } from '../../shared/Services/title.service';
import { CommonService } from '../../shared/Services/common.service';
import { Menu, SubMenu } from '../../menu.enum';
import { environment } from '../../../environments/environment';
import * as L from 'leaflet';

interface Building {
  id: number;
  name: string;
  location_name?: string;
  total_devices: number;
  total_racks: number;
  available_racks: number;
  total_rack_units: number;
  used_rack_units: number;
  available_rack_units: number;
  utilization_percent: number;
  total_buildings: number;
  total_datacenters: number;
  total_device_types: number;
  total_wings: number;
  total_floors: number;
  total_power_kw_source_a?: number;
  total_power_kw_source_b?: number;
  total_power_utilisation?: number;
  latitude: number | null;
  longitude: number | null;
}

@Component({
  selector: 'app-map',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './map.component.html',
  styleUrl: './map.component.scss'
})
export class MapComponent implements OnInit, OnDestroy, AfterViewInit {
  @Input() hideTitle: boolean = false;
  private map: L.Map | null = null;
  private markers: L.Marker[] = [];
  private subscriptions = new Subscription();
  buildings: Building[] = [];
  loading = true;
  error: string | null = null;

  get activeBuildingsCount(): number {
    return this.buildings.length;
  }

  constructor(
    private titleService: TitleService,
    private commonService: CommonService,
    private router: Router,
    @Inject(PLATFORM_ID) private platformId: any
  ) {}

  ngOnInit(): void {
    if (!this.hideTitle) {
      this.titleService.updateTitle('MAP');
    }
    this.loadBuildings();
  }

  ngAfterViewInit(): void {
    if (isPlatformBrowser(this.platformId)) {
      setTimeout(() => {
        if (!this.map) {
          this.initMap();
        }
      }, 100);
    }
  }

  ngOnDestroy(): void {
    this.subscriptions.unsubscribe();
    if (this.map) {
      this.map.remove();
    }
  }

  private loadBuildings(): void {
    this.loading = true;
    this.error = null;

    this.subscriptions.add(
      this.commonService.summary().subscribe({
        next: (res: any) => {
          try {
            // Extract buildings from nested locations.results[].buildings arrays
            const allBuildings: Building[] = [];
            const locations = res?.results || [];
            
            locations.forEach((location: any) => {
              if (location.buildings && Array.isArray(location.buildings)) {
                location.buildings.forEach((building: any) => {
                  // Only include buildings with valid latitude and longitude
                  if (building.latitude != null && building.longitude != null) {
                    // Add location name to building object
                    const buildingWithLocation = {
                      ...building,
                      location_name: location.name
                    };
                    allBuildings.push(buildingWithLocation as Building);
                  }
                });
              }
            });
            
            this.buildings = allBuildings;
            this.loading = false;
            
            if (isPlatformBrowser(this.platformId)) {
              if (this.map) {
                this.updateMapMarkers();
              } else {
                this.initMap();
              }
            }
          } catch (innerErr) {
            console.error('Error processing buildings:', innerErr);
            this.buildings = [];
            this.loading = false;
            this.error = 'Failed to process building data';
            
            if (isPlatformBrowser(this.platformId) && this.map) {
              this.updateMapMarkers();
            }
          }
        },
        error: (err: any) => {
          console.error('API error loading buildings:', err);
          this.buildings = [];
          this.loading = false;
          this.error = `Failed to load buildings. ${err?.message || 'Please check your API connection.'}`;
          
          if (isPlatformBrowser(this.platformId) && this.map) {
            this.updateMapMarkers();
          }
        }
      })
    );
  }

  private initMap(): void {
    if (!isPlatformBrowser(this.platformId) || this.map) {
      return;
    }

    try {
      // Asia's approximate bounds: North ~55°N, South ~-10°S, East ~150°E, West ~25°E
      const asiaBounds: L.LatLngBoundsExpression = [
        [-10.0, 25.0],  // Southwest corner (South, West)
        [55.0, 150.0]   // Northeast corner (North, East)
      ];
      const defaultCenter: L.LatLngExpression = [25.0, 90.0]; // Centered on Asia
      
      this.map = L.map('map-container', {
        center: defaultCenter,
        zoom: 4,
        minZoom: 4,
        maxZoom: 7,
        maxBounds: asiaBounds,
        maxBoundsViscosity: 1.0, // Restrict dragging strictly within bounds
        zoomControl: true,
        attributionControl: true
      });

      // Use offline tiles from assets directory
      const tilePath = environment.map?.tilePath || '/assets/tiles';
      L.tileLayer(`${tilePath}/{z}/{x}/{y}.png`, {
        minZoom: 4,
        maxZoom: 7,
        attribution: 'Tiles &copy; Esri &mdash; Source: Esri, DeLorme, NAVTEQ, USGS, Intermap, iPC, NRCAN, Esri Japan, METI, Esri China (Hong Kong), Esri (Thailand), TomTom, 2012',
        errorTileUrl: 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
      }).addTo(this.map);

      // Set initial view to show all of Asia
      this.map.fitBounds(asiaBounds, {
        padding: [20, 20],
        maxZoom: 7
      });

      this.updateMapMarkers();
      // Don't auto-fit to markers, keep Asia view
    } catch (err) {
      console.error('Error initializing map:', err);
      this.error = 'Failed to initialize map';
    }
  }

  private updateMapMarkers(): void {
    if (!this.map || !isPlatformBrowser(this.platformId) || this.buildings.length === 0) {
      return;
    }

    this.markers.forEach(marker => this.map!.removeLayer(marker));
    this.markers = [];

    this.buildings.forEach((building, index) => {
      const position = this.getBuildingPosition(building, index);
      const icon = L.divIcon({
        className: 'custom-marker',
        html: `<div class="marker-pin">
                 <div class="marker-content">${building.name.charAt(0).toUpperCase()}</div>
               </div>`,
        iconSize: [32, 32],
        iconAnchor: [16, 32],
        popupAnchor: [0, -32]
      });

      const marker = L.marker(position, { icon })
        .addTo(this.map!)
        .bindPopup(this.createPopupContent(building));

      // Show popup on hover (desktop) and touch (mobile)
      marker.on('mouseover', () => {
        marker.openPopup();
      });

    
      // Navigate to building hierarchy page on click
      marker.on('click', () => {
        this.navigateToBuildingHierarchy(building.name);
      });

      this.markers.push(marker);
    });

    // Don't auto-fit to markers, keep the current view (Asia)
  }

  private getBuildingPosition(building: Building, index: number): L.LatLngExpression {
    // Use latitude and longitude from the building data
    if (building.latitude != null && building.longitude != null) {
      return [building.latitude, building.longitude];
    }

    // Default center if coordinates are missing (should not be reached since we filter buildings without coordinates)
    const defaultCenter: L.LatLngExpression = [25.0, 90.0];
    return defaultCenter;
  }

  private createPopupContent(building: Building): string {
    return `
      <div class="building-popup">
        <h3>${building.name || 'N/A'}</h3>
        <p><strong>Total Devices:</strong> ${building.total_devices ?? 'N/A'}</p>
        <p><strong>Total Racks:</strong> ${building.total_racks ?? 'N/A'}</p>
        <p><strong>Total Datacenters:</strong> ${building.total_datacenters ?? 'N/A'}</p>
        <p><strong>Total Device Types:</strong> ${building.total_device_types ?? 'N/A'}</p>
        <p><strong>Total Wings:</strong> ${building.total_wings ?? 'N/A'}</p>
        <p><strong>Total Floors:</strong> ${building.total_floors ?? 'N/A'}</p>
      </div>
    `;
  }

  private fitMapToMarkers(): void {
    if (!this.map || this.markers.length === 0) {
      return;
    }

    try {
      const group = new L.FeatureGroup(this.markers);
      this.map.fitBounds(group.getBounds().pad(0.1), {
        maxZoom: 9
      });
      // Ensure zoom level doesn't go below 4 after fitting bounds
      if (this.map.getZoom() < 4) {
        this.map.setZoom(4);
      }

      if (this.map.getZoom() > 7) {
        this.map.setZoom(7);
      }
      
    } catch (err) {
      console.error('Error fitting map to markers:', err);
    }
  }

  refreshMap(): void {
    // Reset map to default state (Asia view at zoom 4)
    if (this.map && isPlatformBrowser(this.platformId)) {
      // Close any open popups
      this.map.closePopup();
      
      // Reset to default Asia bounds view
      const asiaBounds: L.LatLngBoundsExpression = [
        [-10.0, 25.0],  // Southwest corner (South, West)
        [55.0, 150.0]   // Northeast corner (North, East)
      ];
      
      this.map.fitBounds(asiaBounds, {
        padding: [20, 20],
        maxZoom: 7
      });
      
      // Ensure zoom is at default level 4
      this.map.setZoom(4);
    }
    
    // Reload buildings data
    this.loadBuildings();
  }

  private navigateToBuildingHierarchy(buildingName: string): void {
    // Find the building to get its location name and ID
    const building = this.buildings.find(b => b.name === buildingName);
    const locationName = building?.location_name;
    const buildingId = building?.id;

    // Set location in localStorage so hierarchy component filters by location
    if (locationName) {
      localStorage.setItem('dashboard_location_name', locationName);
      this.titleService.setLoc(locationName);
    }

    // Navigate to building hierarchy page with building name and node ID as query parameters
    const queryParams: any = { building: buildingName };
    if (buildingId) {
      queryParams.node = buildingId;
    }

    this.router.navigate([Menu.Organization + '/' + SubMenu.Buildings], {
      queryParams: queryParams
    });
  }
}

