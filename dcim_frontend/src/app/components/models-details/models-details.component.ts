import { Component, OnInit, OnDestroy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { TitleService } from '../../shared/Services/title.service';
import { ActivatedRoute, Router } from '@angular/router';
import { Subscription } from 'rxjs';
import { ListService } from '../../services/list.service';

@Component({
  selector: 'app-models-details',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './models-details.component.html',
  styleUrls: ['./models-details.component.scss']
})
export class ModelsDetailsComponent implements OnInit, OnDestroy {

  private subscriptions = new Subscription();
  loading = false;

  model: any = null;

  constructor(
    private titleService: TitleService,
    private route: ActivatedRoute,
    private router: Router,
    private listService: ListService
  ) { }

  ngOnInit(): void {
    const modelName = this.route.snapshot.paramMap.get('model_name');

    if (!modelName) {
      console.error("No model name found in route.");
      this.router.navigate(['/']);
      return;
    }

    this.fetchModelDetails(modelName);
  }

  ngOnDestroy(): void {
    this.subscriptions.unsubscribe();
  }

  /** Fetch model details */
  fetchModelDetails(name: string): void {
    this.loading = true;

    try {
      const sub = this.listService.getDetails('models', name).subscribe({
        next: (res: any) => {
          try {
            const data = res?.data;
            this.model = this.mapModelDetails(data);

            if (this.model?.name) {
              this.titleService.updateTitle(`Model: ${this.model.name}`);
            }
          } catch (innerErr) {
            console.error("Error mapping model details:", innerErr);
          }
        },
        error: (err: any) => {
          console.error("API error while fetching model details:", err);
        },
        complete: () => {
          this.loading = false; // FINALLY
        }
      });

      this.subscriptions.add(sub);

    } catch (outerErr) {
      console.error("Unexpected error in fetchModelDetails:", outerErr);
      this.loading = false;
    }
  }

  /** Map API response into UI-friendly structure */
  private mapModelDetails(data: any) {
    if (!data) return null;

    return {
      id: data.id,
      name: data.name,
      description: data.description ?? null,
      u_height: data.height ?? null,

      manufacturer: data.make?.name ?? null,
      device_type: data.device_type?.name ?? null,

      // Additional relationships if needed later
      stats: data.stats ?? null
    };
  }
}
